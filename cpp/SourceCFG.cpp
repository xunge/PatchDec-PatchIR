#include "PatchIR.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Local.h"

using namespace llvm;
namespace patchir {
// Bypass exactly one empty edge without simplifying its controlling branch.
// LLVM's general empty-block helper may fold a branch with identical targets,
// which loses the observable UB of branching on poison.
static bool bypassEmpty(BasicBlock *B) {
  auto *Br = dyn_cast<BranchInst>(B->getTerminator());
  if (B->size() != 1 || !Br || !Br->isUnconditional() || Br->hasMetadata() ||
      B->hasAddressTaken() || pred_empty(B))
    return false;
  BasicBlock *Dest = Br->getSuccessor(0);
  if (Dest == B || Dest->isEHPad())
    return false;
  SmallVector<BasicBlock *, 8> Preds(predecessors(B));
  for (auto *P : Preds)
    if (!isa<BranchInst>(P->getTerminator()) &&
        !isa<SwitchInst>(P->getTerminator()))
      return false;
  for (auto &Phi : Dest->phis()) {
    Value *V = Phi.getIncomingValueForBlock(B);
    for (auto *P : Preds) {
      int Index = Phi.getBasicBlockIndex(P);
      if (Index >= 0 && Phi.getIncomingValue(Index) != V)
        return false;
    }
  }
  for (auto &Phi : Dest->phis()) {
    Value *V = Phi.getIncomingValueForBlock(B);
    for (auto *P : Preds)
      Phi.addIncoming(V, P);
    Phi.removeIncomingValue(B, false);
  }
  for (auto *P : Preds) {
    auto *T = P->getTerminator();
    for (unsigned N = 0; N < T->getNumSuccessors(); ++N)
      if (T->getSuccessor(N) == B)
        T->setSuccessor(N, Dest);
  }
  B->eraseFromParent();
  return true;
}
// Do not use SimplifyCFG/InstCombine here: preserve source guard structure,
// calls and branch-on-poison behavior rather than applying broad refinements.
void simplifySourceCFG(Function &F) {
  bool Changed;
  do {
    Changed = false;
    for (auto It = F.begin(); It != F.end();) {
      BasicBlock *B = &*It++;
      auto *R = dyn_cast<ReturnInst>(B->getTerminator());
      if (!R || B == &F.getEntryBlock() || B->hasAddressTaken() ||
          R->hasMetadata())
        continue;
      auto *Phi = dyn_cast_or_null<PHINode>(R->getReturnValue());
      // Only a bare return or one local phi used solely by this return.
      if (B->size() != 1 && !(B->size() == 2 && Phi && Phi->getParent() == B &&
                              Phi->hasOneUse() && !Phi->hasMetadata()))
        continue;
      SmallVector<BasicBlock *, 8> Preds;
      for (auto *P : predecessors(B)) {
        auto *Br = dyn_cast<BranchInst>(P->getTerminator());
        if (Br && Br->isUnconditional() && !Br->hasMetadata() && !P->isEHPad())
          Preds.push_back(P);
      }
      for (auto *P : Preds) {
        FoldReturnIntoUncondBranch(R, B, P);
        Changed = true;
      }
      // Delete only exits made predecessor-free by this transformation. Never
      // blanket-delete the original module's unreachable components.
      if (!Preds.empty() && pred_empty(B))
        DeleteDeadBlock(B);
    }
    for (auto It = std::next(F.begin()); It != F.end();) {
      BasicBlock *B = &*It++;
      Changed |= bypassEmpty(B);
    }
    for (auto &B : F)
      for (auto It = B.begin(); It != B.end();) {
        Instruction &I = *It++;
        // Keep calls, memory and integer div/rem (including immediate UB).
        // LLVM trivial-dead alone permits undefined-behavior refinements.
        if (!isa<CallBase>(I) && !I.mayReadOrWriteMemory() &&
            !I.hasMetadata() && !I.isIntDivRem() &&
            isSafeToSpeculativelyExecute(&I) &&
            isInstructionTriviallyDead(&I)) {
          I.eraseFromParent();
          Changed = true;
        }
      }
  } while (Changed);
}
} // namespace patchir
