#pragma once
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Support/JSON.h"
#include <string>
#include <vector>
namespace patchir {
struct Origin {
  llvm::WeakTrackingVH value;
  std::string function, block, text;
  unsigned ordinal;
};
std::string operand(const llvm::Value *V);
std::string instruction(const llvm::Instruction &I);
std::vector<Origin> capture(llvm::Module &M);
void simplifySourceCFG(llvm::Function &F);
void expressionStage(llvm::Function &F, bool Simplify);
void cfgStage(llvm::Function &F, bool Cleanup = true);
void namingStage(llvm::Module &M);
llvm::json::Object inspectInput(llvm::Module &M);
llvm::json::Object analyze(llvm::Module &M, llvm::FunctionAnalysisManager &FAM,
                           const std::vector<Origin> &Origins, bool Raw);
void rename(llvm::Module &M, llvm::StringRef Path);
void writeModule(llvm::Module &M, llvm::StringRef Path);
} // namespace patchir
