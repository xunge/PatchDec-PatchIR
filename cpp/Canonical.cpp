#include "PatchIR.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include <algorithm>
#include <map>
using namespace llvm;
namespace patchir {
std::string operand(const Value *V) {
  std::string S;
  raw_string_ostream OS(S);
  V->printAsOperand(OS, false);
  return S;
}
std::string instruction(const Instruction &I) {
  std::string S;
  raw_string_ostream OS(S);
  I.print(OS);
  return S;
}
std::vector<Origin> capture(Module &M) {
  std::vector<Origin> R;
  for (auto &F : M) {
    unsigned N = 0;
    for (auto &B : F)
      for (auto &I : B)
        R.push_back({WeakTrackingVH(&I), F.getName().str(), operand(&B),
                     instruction(I), N++});
  }
  return R;
}
// A shallow structural key avoids original names and recursive expansion of
// cycles.
static std::string key(Value *V) {
  if (auto *A = dyn_cast<Argument>(V))
    return "0arg" + std::to_string(A->getArgNo());
  if (auto *I = dyn_cast<Instruction>(V)) {
    std::string S = "1" + std::string(I->getOpcodeName());
    for (auto &U : I->operands()) {
      if (isa<Constant>(U.get()))
        S += operand(U.get());
      else if (auto *A = dyn_cast<Argument>(U.get()))
        S += "arg" + std::to_string(A->getArgNo());
    }
    return S;
  }
  return "2" + operand(V);
}
static void canonicalOps(Function &F, bool Expr, bool CFG) {
  // Removing a single-use boolean NOT and swapping branch edges is exact even
  // for poison/undef: both versions branch on the same single dynamic value.
  if (CFG) for (auto &B : F)
    if (auto *Br = dyn_cast<BranchInst>(B.getTerminator())) {
      if (!Br->isConditional())
        continue;
      auto *Not = dyn_cast<BinaryOperator>(Br->getCondition());
      if (!Not || Not->getOpcode() != Instruction::Xor || !Not->hasOneUse() ||
          Not->hasMetadata())
        continue;
      for (unsigned N = 0; N != 2; ++N) {
        auto *C = dyn_cast<ConstantInt>(Not->getOperand(N));
        if (C && C->isOne() && C->getType()->isIntegerTy(1)) {
          Br->setCondition(Not->getOperand(1 - N));
          Br->swapSuccessors();
          Not->eraseFromParent();
          break;
        }
      }
    }
  for (auto &B : F)
    for (auto &I : B) {
      if (auto *C = dyn_cast<ICmpInst>(&I)) {
        if (Expr && key(C->getOperand(1)) < key(C->getOperand(0)))
          C->swapOperands();
        if (CFG && C->hasOneUse())
          if (auto *Br = dyn_cast<BranchInst>(*C->user_begin())) {
            if (Br->isConditional() && Br->getCondition() == C) {
              auto P = C->getPredicate();
              if (P == CmpInst::ICMP_NE || P == CmpInst::ICMP_SGE ||
                  P == CmpInst::ICMP_SGT || P == CmpInst::ICMP_UGE ||
                  P == CmpInst::ICMP_UGT) {
                C->setPredicate(CmpInst::getInversePredicate(P));
                Br->swapSuccessors(); // also updates branch weights
              }
            }
          }
      } else if (auto *BO = dyn_cast<BinaryOperator>(&I)) {
        if (Expr && BO->getType()->isIntOrIntVectorTy() && BO->isCommutative() &&
            key(BO->getOperand(1)) < key(BO->getOperand(0)))
          BO->swapOperands();
      }
      // Profile metadata is positional; retain case order when any is present.
      if (auto *SW = dyn_cast<SwitchInst>(&I))
        if (CFG && !SW->hasMetadata()) {
          std::vector<std::pair<ConstantInt *, BasicBlock *>> Cases;
          for (auto C : SW->cases())
            Cases.emplace_back(C.getCaseValue(), C.getCaseSuccessor());
          llvm::sort(Cases, [](auto &A, auto &B) {
            return A.first->getValue().ult(B.first->getValue());
          });
          unsigned N = 0;
          for (auto C : SW->cases()) {
            C.setValue(Cases[N].first);
            C.setSuccessor(Cases[N].second);
            ++N;
          }
        }
    }
}
static std::vector<BasicBlock *> ordered(Function &F) {
  std::vector<BasicBlock *> R, Work{&F.getEntryBlock()};
  SmallPtrSet<BasicBlock *, 32> Seen;
  while (!Work.empty()) {
    auto *B = Work.back();
    Work.pop_back();
    if (!Seen.insert(B).second)
      continue;
    R.push_back(B);
    std::vector<BasicBlock *> Next;
    if (auto *SW = dyn_cast<SwitchInst>(B->getTerminator())) {
      Next.push_back(SW->getDefaultDest());
      std::vector<std::pair<APInt, BasicBlock *>> Cases;
      for (auto C : SW->cases())
        Cases.emplace_back(C.getCaseValue()->getValue(), C.getCaseSuccessor());
      llvm::sort(Cases, [](auto &A, auto &B) { return A.first.ult(B.first); });
      for (auto &C : Cases)
        Next.push_back(C.second);
    } else
      for (auto *S : successors(B))
        Next.push_back(S);
    for (auto It = Next.rbegin(); It != Next.rend(); ++It)
      Work.push_back(*It);
  }
  // Preserve disconnected components conservatively, without inventing paths.
  for (auto &B : F)
    if (!Seen.count(&B))
      R.push_back(&B);
  return R;
}
static void simplifyExact(Function &F, bool Constants, bool Identities) {
  // Only fold total scalar integer operations without overflow/exact flags.
  // In particular, do not turn trapping div/rem into a poison constant.
  bool Changed;
  do {
    Changed = false;
    for (auto &B : F)
      for (auto It = B.begin(); It != B.end();) {
        Instruction &I = *It++;
        // Exact identities retain the operand, including poison/undef. Never
        // use x*0, x-x or CSE here: these can discard poison or correlate undef.
        Value *Identity = nullptr;
        if (Identities && !I.hasMetadata()) {
          if (auto *G = dyn_cast<GetElementPtrInst>(&I))
            if (G->hasAllZeroIndices() &&
                G->getType() == G->getPointerOperandType())
              Identity = G->getPointerOperand();
          if (auto *BO = dyn_cast<BinaryOperator>(&I))
            if (BO->getType()->isIntegerTy())
              for (unsigned N = 0; N != 2; ++N) {
                auto *C = dyn_cast<ConstantInt>(BO->getOperand(N));
                if (!C) continue;
                bool Neutral = false;
                switch (BO->getOpcode()) {
                case Instruction::Add:
                case Instruction::Or:
                case Instruction::Xor: Neutral = C->isZero(); break;
                case Instruction::Sub: Neutral = N == 1 && C->isZero(); break;
                case Instruction::Mul:
                  // In i1 the bit-pattern 1 is signed -1: -1 * -1
                  // overflows, so mul nsw i1 x, 1 is not an identity.
                  Neutral = C->isOne() &&
                    !(BO->getType()->isIntegerTy(1) && BO->hasNoSignedWrap());
                  break;
                case Instruction::And: Neutral = C->isMinusOne(); break;
                default: break;
                }
                // nsw/nuw and disjoint cannot fail for these neutral constants.
                if (Neutral) Identity = BO->getOperand(1 - N);
              }
        }
        if (Identity) {
          I.replaceAllUsesWith(Identity);
          I.eraseFromParent();
          Changed = true;
          continue;
        }
        bool Safe = isa<ICmpInst>(I);
        if (auto *BO = dyn_cast<BinaryOperator>(&I)) {
          switch (BO->getOpcode()) {
          case Instruction::Add:
          case Instruction::Sub:
          case Instruction::Mul:
            Safe = !BO->hasNoSignedWrap() && !BO->hasNoUnsignedWrap();
            break;
          case Instruction::And:
          case Instruction::Xor:
            Safe = true;
            break;
          case Instruction::Or:
            Safe = !cast<PossiblyDisjointInst>(BO)->isDisjoint();
            break;
          default:
            break;
          }
        }
        if (!Constants || !Safe || I.hasMetadata() || I.getNumOperands() != 2 ||
            !isa<ConstantInt>(I.getOperand(0)) ||
            !isa<ConstantInt>(I.getOperand(1)))
          continue;
        if (auto *C =
                ConstantFoldInstruction(&I, F.getParent()->getDataLayout())) {
          I.replaceAllUsesWith(C);
          I.eraseFromParent();
          Changed = true;
        }
      }
  } while (Changed);
}
void expressionStage(Function &F, bool Simplify) {
  simplifyExact(F, Simplify, Simplify);
  canonicalOps(F, true, false);
}
void cfgStage(Function &F, bool Cleanup) {
  if (Cleanup) simplifySourceCFG(F);
  canonicalOps(F, false, true);
  if (!Cleanup) return;
  // LLVM utility refuses address-taken, EH and non-unique predecessor merges.
  for (auto It = std::next(F.begin()); It != F.end();) {
    BasicBlock *B = &*It++;
    auto *Pred = B->getSinglePredecessor();
    auto *Br = Pred ? dyn_cast<BranchInst>(Pred->getTerminator()) : nullptr;
    if (Br && Br->isUnconditional() && !Br->hasMetadata())
      MergeBlockIntoPredecessor(B);
  }
}
static void sortPhiInputs(Function &F) {
  for (auto &B : F)
    for (auto &I : B)
      if (auto *P = dyn_cast<PHINode>(&I)) {
        std::vector<std::pair<BasicBlock *, Value *>> Incoming;
        for (unsigned N = 0; N < P->getNumIncomingValues(); ++N)
          Incoming.emplace_back(P->getIncomingBlock(N), P->getIncomingValue(N));
        llvm::stable_sort(Incoming, [](auto &A, auto &B) {
          return A.first->getName() < B.first->getName();
        });
        for (unsigned N = 0; N < Incoming.size(); ++N) {
          P->setIncomingBlock(N, Incoming[N].first);
          P->setIncomingValue(N, Incoming[N].second);
        }
      }
}
void namingStage(Module &M) {
  M.setModuleIdentifier("");
  M.setSourceFileName("");
  auto ByName = [](const auto &A, const auto &B) {
    return A.getName() < B.getName();
  };
  M.getFunctionList().sort(ByName);
  std::vector<GlobalVariable *> Globals;
  for (auto &G : M.globals())
    Globals.push_back(&G);
  llvm::sort(Globals,
             [](auto *A, auto *B) { return A->getName() < B->getName(); });
  for (auto *G : Globals) {
    G->removeFromParent();
    M.insertGlobalVariable(G);
  }
  std::vector<GlobalAlias *> Aliases;
  for (auto &G : M.aliases())
    Aliases.push_back(&G);
  llvm::sort(Aliases,
             [](auto *A, auto *B) { return A->getName() < B->getName(); });
  for (auto *G : Aliases) {
    G->removeFromParent();
    M.insertAlias(G);
  }
  std::vector<GlobalIFunc *> IFuncs;
  for (auto &G : M.ifuncs())
    IFuncs.push_back(&G);
  llvm::sort(IFuncs,
             [](auto *A, auto *B) { return A->getName() < B->getName(); });
  for (auto *G : IFuncs) {
    G->removeFromParent();
    M.insertIFunc(G);
  }
  for (auto &F : M) {
    for (auto &A : F.args())
      A.setName("");
    for (auto &B : F) {
      B.setName("");
      for (auto &I : B)
        I.setName("");
    }
    unsigned A = 0;
    for (auto &Arg : F.args())
      Arg.setName("a" + std::to_string(A++));
    if (F.isDeclaration())
      continue;
    auto Order = ordered(F);
    for (auto *B : Order)
      F.splice(F.end(), &F, B->getIterator());
    unsigned BN = 0;
    for (auto *B : Order) {
      B->setName("r" + std::to_string(BN));
      unsigned N = 0;
      for (auto &I : *B)
        if (!I.getType()->isVoidTy())
          I.setName("v" + std::to_string(BN) + "_" + std::to_string(N++));
      ++BN;
    }
    sortPhiInputs(F);
  }
}
void rename(Module &M, StringRef Path) {
  auto Buf = MemoryBuffer::getFile(Path);
  if (!Buf)
    report_fatal_error("Cannot read alignment map");
  auto Parsed = json::parse((*Buf)->getBuffer());
  if (!Parsed)
    report_fatal_error("Invalid alignment JSON");
  auto *Root = Parsed->getAsObject();
  if (!Root)
    report_fatal_error("Alignment must be an object");
  json::Object *Orders = nullptr;
  bool RefKeys = Root->getInteger("schema_version") == 3;
  bool SortPhi = !RefKeys || Root->getBoolean("sort_phi").value_or(true);
  if (Root->getInteger("schema_version") == 2 || RefKeys) {
    Orders = Root->getObject("region_order");
    Root = Root->getObject("names");
    if (!Root || !Orders)
      report_fatal_error("Alignment schema 2 needs names and region_order");
  }
  for (auto &F : M) {
    auto *Map = Root->getObject(F.getName());
    if (!Map)
      continue;
    std::map<std::string, BasicBlock *> OriginalBlocks;
    if (RefKeys) for (auto &B : F) OriginalBlocks[operand(&B).substr(1)] = &B;
    std::vector<std::pair<Value *, std::string>> Changes;
    std::map<std::string, Value *> Targets;
    auto Collect = [&](Value &V) {
      if (V.getType()->isVoidTy()) return;
      std::string Key = RefKeys ? operand(&V).substr(1) : (V.hasName() ? V.getName().str() : operand(&V).substr(1));
      auto Name = Map->getString(Key);
      if (!Name) return;
      std::string Target = Name->str();
      if (Target.empty() || Targets.count(Target))
        report_fatal_error("Non-bijective alignment");
      Targets[Target] = &V;
      Changes.emplace_back(&V, Target);
    };
    for (auto &A : F.args())
      Collect(A);
    for (auto &B : F) {
      Collect(B);
      for (auto &I : B)
        Collect(I);
    }
    for (auto &C : Changes)
      C.first->setName("");
    for (auto &C : Changes)
      C.first->setName(C.second);
    if (Orders)
      if (auto *Order = Orders->getArray(F.getName())) {
        std::map<std::string, BasicBlock *> Blocks;
        if (RefKeys) Blocks = OriginalBlocks;
        else for (auto &B : F) Blocks[B.hasName() ? B.getName().str() : operand(&B).substr(1)] = &B;
        std::vector<BasicBlock *> Layout;
        for (auto &Name : *Order) {
          auto S = Name.getAsString();
          if (!S || !Blocks.count(S->str()))
            report_fatal_error("Invalid alignment block order");
          Layout.push_back(Blocks[S->str()]);
          Blocks.erase(S->str());
        }
        if (!Blocks.empty() || Layout.empty() || Layout.front() != &F.getEntryBlock())
          report_fatal_error("Alignment block order must retain every block and entry");
        for (auto *B : Layout)
          F.splice(F.end(), &F, B->getIterator());
      }
    if (SortPhi) sortPhiInputs(F);
  }
}
void writeModule(Module &M, StringRef Path) {
  std::error_code EC;
  raw_fd_ostream OS(Path, EC, sys::fs::OF_Text);
  if (EC)
    report_fatal_error(Twine("Cannot write PatchIR: ") + EC.message());
  std::string S;
  raw_string_ostream Text(S);
  M.print(Text, nullptr);
  OS << "; PatchIR 1 / LLVM 18\n";
  // Only discard lexical comments, never quoted strings or semantic tokens.
  // This removes printer-generated predecessor use-list ordering noise.
  SmallVector<StringRef, 256> Lines;
  StringRef(S).split(Lines, '\n');
  for (auto Line : Lines) {
    bool Quoted = false;
    size_t N = 0;
    for (; N < Line.size(); ++N) {
      if (Line[N] == '"')
        Quoted = !Quoted;
      if (!Quoted && Line[N] == ';')
        break;
    }
    auto Code = Line.take_front(N).rtrim();
    if (!Code.empty())
      OS << Code << '\n';
  }
  OS.flush();
  if (OS.has_error())
    report_fatal_error("PatchIR write failed");
}
} // namespace patchir
