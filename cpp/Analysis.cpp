#include "PatchIR.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/MemorySSA.h"
#include "llvm/Analysis/PostDominators.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include <set>
using namespace llvm;
namespace patchir {
static std::string structuralType(Type *T) {
  std::string S;
  if (auto *ST = dyn_cast<StructType>(T)) {
    if (ST->isOpaque()) return "opaque_record";
    S = ST->isPacked() ? "<{" : "{";
    for (unsigned N = 0; N < ST->getNumElements(); ++N) {
      if (N) S += ", ";
      S += structuralType(ST->getElementType(N));
    }
    return S + (ST->isPacked() ? "}>" : "}");
  }
  if (auto *A = dyn_cast<ArrayType>(T))
    return "[" + std::to_string(A->getNumElements()) + " x " +
           structuralType(A->getElementType()) + "]";
  raw_string_ostream OS(S);
  T->print(OS, false, true);
  return S;
}
static std::string type(Type *T) {
  std::string S;
  raw_string_ostream OS(S);
  T->print(OS);
  return S;
}
static json::Array unresolvedGlobals(Value *Root) {
  SmallVector<Value *, 8> Work{Root};
  SmallPtrSet<Value *, 16> Seen;
  std::set<std::string> Names;
  while (!Work.empty()) {
    Value *V = Work.pop_back_val();
    if (!Seen.insert(V).second) continue;
    if (auto *G = dyn_cast<GlobalVariable>(V)) {
      if (!G->hasInitializer()) Names.insert(operand(G));
      continue;
    }
    // Follow constant expressions/aggregates, not function bodies or SSA
    // definitions. Every instruction's own operands are visited separately.
    if (isa<GlobalValue>(V)) continue;
    if (auto *C = dyn_cast<Constant>(V))
      for (auto &U : C->operands()) Work.push_back(U.get());
  }
  json::Array Result;
  for (const auto &Name : Names) Result.push_back(Name);
  return Result;
}
json::Object inspectInput(Module &M) {
  json::Object ConstantReturns;
  unsigned Instructions = 0, Functions = 0;
  for (auto &F : M) {
    if (F.isDeclaration())
      continue;
    ++Functions;
    for (auto &B : F)
      Instructions += B.size();
    if (F.size() != 1 || F.front().size() != 1)
      continue;
    auto *R = dyn_cast<ReturnInst>(F.front().getTerminator());
    if (R && R->getReturnValue() && isa<Constant>(R->getReturnValue()))
      ConstantReturns[F.getName()] = operand(R->getReturnValue());
  }
  return json::Object{{"function_count", Functions},
                      {"instruction_count", Instructions},
                      {"constant_return_only", std::move(ConstantReturns)}};
}
json::Object analyze(Module &M, FunctionAnalysisManager &FAM,
                     const std::vector<Origin> &Origins, bool Raw) {
  json::Array Functions, Sources, Diagnostics, Unsupported;
  SmallPtrSet<const Value *, 8> Retained;
  for (auto Name : {"llvm.used", "llvm.compiler.used"})
    if (auto *G = M.getGlobalVariable(Name))
      if (G->hasInitializer())
        for (auto &V : G->getInitializer()->operands())
          Retained.insert(V->stripPointerCasts());
  Diagnostics.push_back(
      "Equivalence not proved: verifier checks well-formedness only.");
  Diagnostics.push_back(
      "CFG/phi/select, loop optimization and metadata differences may remain.");
  if (!Raw)
    Diagnostics.push_back("SROA/mem2reg use LLVM defined-behavior refinement; "
                          "exact poison/undef equivalence is not asserted.");
  auto LocalName = [](const Value &V) -> std::string {
    if (V.getType()->isVoidTy()) return "";
    return operand(&V).substr(1);
  };
  DenseMap<const Instruction *, std::string> IDs;
  DenseMap<const Value *, std::string> UIDs;
  for (auto &F : M) {
    unsigned AN=0, BN=0;
    for (auto &A:F.args()) UIDs[&A]="arg."+std::to_string(AN++);
    for (auto &B:F) {
      UIDs[&B]="block."+std::to_string(BN++);
      unsigned N=0;
      for (auto &I:B) {
        IDs[&I]=LocalName(B)+".i"+std::to_string(N);
        UIDs[&I]=UIDs[&B]+".i"+std::to_string(N++);
      }
    }
  }
  for (auto &F : M) {
    if (F.isDeclaration())
      continue;
    auto &DT = FAM.getResult<DominatorTreeAnalysis>(F);
    auto &PDT = FAM.getResult<PostDominatorTreeAnalysis>(F);
    auto &LI = FAM.getResult<LoopAnalysis>(F);
    auto &MSSA = FAM.getResult<MemorySSAAnalysis>(F).getMSSA();
    (void)FAM.getResult<AAManager>(F); // MemorySSA walker uses AA for clobbers.
    auto MemID = [&](MemoryAccess *MA) -> std::string {
      if (!MA || MSSA.isLiveOnEntryDef(MA))
        return "liveOnEntry";
      if (auto *UD = dyn_cast<MemoryUseOrDef>(MA))
        return IDs.lookup(UD->getMemoryInst());
      return LocalName(*MA->getBlock()) + ".memory_phi";
    };
    json::Array Blocks, Args;
    for (auto &A : F.args())
      Args.push_back(
          json::Object{{"name", LocalName(A)}, {"raw_name", A.getName().str()}, {"ref", operand(&A)}, {"named", A.hasName()}, {"uid", UIDs[&A]}, {"type", type(A.getType())}});
    for (auto &B : F) {
      json::Array Insts, Succs;
      for (auto *S : successors(&B))
        Succs.push_back(LocalName(*S));
      bool Reachable = DT.isReachableFromEntry(&B);
      if (!Reachable)
        Diagnostics.push_back(
            F.getName().str() +
            ": unreachable region retained: " + B.getName().str());
      for (auto &I : B) {
        if (isa<IndirectBrInst>(I) || isa<CallBrInst>(I) || I.isEHPad() ||
            (isa<SwitchInst>(I) && I.hasMetadata()))
          Unsupported.push_back(F.getName().str() +
                                ": conservative normalization for " +
                                I.getOpcodeName());
        auto Ref = [&](Value *V) {
          std::string Kind=isa<Argument>(V) ? "argument" : isa<BasicBlock>(V) ? "block" : isa<Instruction>(V) ? "instruction" : "constant";
          json::Object R{{"kind",Kind},{"uid",UIDs.lookup(V)},{"text",operand(V)}, {"type",type(V->getType())}};
          auto Missing = unresolvedGlobals(V);
          if (!Missing.empty()) R["unresolved_globals"] = std::move(Missing);
          if (auto *G = dyn_cast<GlobalVariable>(V)) {
            R["global_content"] = G->hasInitializer() ? "available" : "unavailable";
            R["global_type"] = structuralType(G->getValueType());
          }
          // Content is a correspondence hint, never permission to merge objects.
          if (auto *G = dyn_cast<GlobalVariable>(V))
            if (G->isConstant() && G->hasLocalLinkage() && G->hasGlobalUnnamedAddr() && G->hasInitializer() &&
                !G->isExternallyInitialized() && !G->isThreadLocal())
              if (auto *D = dyn_cast<ConstantDataArray>(G->getInitializer()))
                if (D->isString()) {
                  R["model_constant"] = "const.bytes(" + operand(D) +
                    (G->getAddressSpace() ? ", as=" + std::to_string(G->getAddressSpace()) : "") + ")";
                  R["match_constant"] = "string.global(as=" + std::to_string(G->getAddressSpace()) +
                    "," + type(D->getType()) + "," + operand(D) + ")";
                }
          return R;
        };
        json::Array Ops, Refs;
        for (auto &U : I.operands()) {
          Value *V=U.get();
          Ops.push_back(operand(V));
          Refs.push_back(Ref(V));
        }
        json::Object J{{"id", IDs.lookup(&I)},
                       {"name", LocalName(I)}, {"raw_name", I.getName().str()},
                       {"ref", I.getType()->isVoidTy() ? "" : operand(&I)},
                       {"named", I.hasName()}, {"uid", UIDs[&I]},
                       {"operand_refs", std::move(Refs)},
                       {"opcode", I.getOpcodeName()},
                       {"type", type(I.getType())},
                       {"text", instruction(I)},
                       {"operands", std::move(Ops)},
                       {"reads_memory", I.mayReadFromMemory()},
                       {"writes_memory", I.mayWriteToMemory()},
                       {"side_effects", I.mayHaveSideEffects()}};
        if (auto *P = dyn_cast<PHINode>(&I)) {
          json::Array Incoming;
          for (unsigned N=0; N<P->getNumIncomingValues(); ++N)
            Incoming.push_back(json::Object{{"value",Ref(P->getIncomingValue(N))},
                                           {"block",Ref(P->getIncomingBlock(N))}});
          J["phi_incoming"] = std::move(Incoming);
        }
        // Presentation only: do not mutate the verified module.
        Instruction *Copy = I.clone();
        Copy->setName(I.getName());
        SmallVector<std::pair<unsigned, MDNode *>, 8> MDs;
        Copy->getAllMetadata(MDs);
        for (auto &MD : MDs) Copy->setMetadata(MD.first, nullptr);
        J["model_text"] = I.hasName() || I.getType()->isVoidTy() ? instruction(*Copy) : instruction(I);
        J["model_value_type"] = structuralType(I.getType());
        Copy->deleteValue();
        bool Atomic = isa<AtomicRMWInst>(I) || isa<AtomicCmpXchgInst>(I);
        if (auto *L = dyn_cast<LoadInst>(&I)) Atomic |= L->isAtomic();
        if (auto *S = dyn_cast<StoreInst>(&I)) Atomic |= S->isAtomic();
        J["model_keep_alignment"] = Atomic;
        J["has_metadata"] = I.hasMetadata();
        if (auto *L = dyn_cast<LoadInst>(&I)) {
          std::string Text=instruction(I);
          auto Pos=Text.rfind(", align ");
          J["model_load_suffix"] = Pos==std::string::npos ? "" : Text.substr(Pos);
        }
        if (auto *G = dyn_cast<GetElementPtrInst>(&I)) {
          std::string SourceType;
          raw_string_ostream SourceOS(SourceType);
          G->getSourceElementType()->print(SourceOS,false,true);
          J["model_source_type"]=SourceType;
          J["address_value_type"] = structuralType(G->getResultElementType());
          const auto &DL = M.getDataLayout();
          APInt Offset(DL.getIndexTypeSizeInBits(G->getType()), 0);
          if (!G->getType()->isVectorTy() && G->accumulateConstantOffset(DL, Offset)) {
            SmallString<32> Number;
            Offset.toString(Number, 10, true);
            J["model_address"] = json::Object{
              {"base", operand(G->getPointerOperand())},
              {"offset", Number.str().str()},
              {"index_bits", Offset.getBitWidth()},
              {"address_space", G->getPointerAddressSpace()},
              {"inbounds", G->isInBounds()}};
            if (G->hasOneUse())
              if (auto *L = dyn_cast<LoadInst>(*G->user_begin()))
                if (G->getNextNode() == L && !L->isAtomic() && !L->isVolatile())
                  J["model_fold_into"] = IDs.lookup(L);
          }
        }
        Value *Address = nullptr;
        if (auto *L = dyn_cast<LoadInst>(&I))
          Address = L->getPointerOperand();
        else if (auto *S = dyn_cast<StoreInst>(&I))
          Address = S->getPointerOperand();
        else if (auto *R = dyn_cast<AtomicRMWInst>(&I))
          Address = R->getPointerOperand();
        else if (auto *C = dyn_cast<AtomicCmpXchgInst>(&I))
          Address = C->getPointerOperand();
        if (Address) {
          J["memory_address"] = operand(Address);
          J["memory_base"] = operand(getUnderlyingObject(Address));
        }
        if (auto *MA = MSSA.getMemoryAccess(&I))
          J["memory_clobber"] =
              MemID(MSSA.getWalker()->getClobberingMemoryAccess(MA));
        Insts.push_back(std::move(J));
      }
      auto *DN = DT.getNode(&B);
      auto *PN = PDT.getNode(&B);
      json::Object BJ{{"name", LocalName(B)}, {"raw_name", B.getName().str()},
                      {"ref", operand(&B)}, {"named", B.hasName()}, {"uid", UIDs[&B]},
                      {"reachable", Reachable},
                      {"loop_depth", LI.getLoopDepth(&B)},
                      {"successors", std::move(Succs)},
                      {"instructions", std::move(Insts)}};
      if (DN && DN->getIDom())
        BJ["dominator"] = LocalName(*DN->getIDom()->getBlock());
      if (PN && PN->getIDom() && PN->getIDom()->getBlock())
        BJ["postdominator"] = LocalName(*PN->getIDom()->getBlock());
      if (auto *MP = MSSA.getMemoryAccess(&B)) {
        json::Array Incoming;
        for (unsigned N = 0; N < MP->getNumIncomingValues(); ++N)
          Incoming.push_back(
              json::Object{{"region", LocalName(*MP->getIncomingBlock(N))},
                           {"memory", MemID(MP->getIncomingValue(N))}});
        BJ["memory_phi"] = std::move(Incoming);
      }
      Blocks.push_back(std::move(BJ));
    }
    std::string Definition;
    raw_string_ostream FunctionText(Definition);
    F.print(FunctionText);
    json::Object ModelTypes, RecordLayouts;
    for (auto *ST : M.getIdentifiedStructTypes()) {
      std::string Name;
      raw_string_ostream OS(Name);
      ST->print(OS, false, true);
      ModelTypes[Name] = structuralType(ST);
      if (ST->isSized()) {
        const auto &DL = M.getDataLayout();
        const auto *Layout = DL.getStructLayout(ST);
        json::Array Fields;
        bool Fixed = true;
        for (unsigned N = 0; N < ST->getNumElements(); ++N) {
          auto Size = DL.getTypeAllocSize(ST->getElementType(N));
          if (Size.isScalable()) { Fixed = false; break; }
          Fields.push_back(json::Object{{"offset", Layout->getElementOffset(N).getFixedValue()},
              {"size", Size.getFixedValue()}, {"type", structuralType(ST->getElementType(N))}});
        }
        if (Fixed)
          RecordLayouts[Name] = json::Object{{"size", Layout->getSizeInBytes().getFixedValue()},
              {"alignment", Layout->getAlignment().value()}, {"fields", std::move(Fields)}};
      }
    }
    Functions.push_back(json::Object{{"name", F.getName()},
                                     {"model_types", std::move(ModelTypes)},
                                     {"record_layouts", std::move(RecordLayouts)},
                                     {"retained", Retained.count(&F) != 0},
                                     {"definition", Definition},
                                     {"arguments", std::move(Args)},
                                     {"regions", std::move(Blocks)}});
  }
  for (auto &O : Origins) {
    json::Object J{{"function", O.function},
                   {"block", O.block},
                   {"ordinal", O.ordinal},
                   {"original", O.text}};
    Value *V = O.value;
    if (!V)
      J["status"] = "eliminated_or_untracked";
    else {
      J["status"] = "surviving_or_replaced_value";
      J["value"] = operand(V);
      if (auto *I = dyn_cast<Instruction>(V))
        J["instruction"] = IDs.lookup(I);
    }
    Sources.push_back(std::move(J));
  }
  return json::Object{{"schema_version", 1},
                      {"llvm_major", 18},
                      {"mode", Raw ? "raw" : "ssa"},
                      {"functions", std::move(Functions)},
                      {"origins", std::move(Sources)},
                      {"diagnostics", std::move(Diagnostics)},
                      {"unsupported_normalization", std::move(Unsupported)}};
}
} // namespace patchir
