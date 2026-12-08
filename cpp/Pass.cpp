#include "PatchIR.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/FormatVariadic.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Utils/Mem2Reg.h"
#include <cstdlib>
using namespace llvm;
namespace {
struct NormalizationStage : PassInfoMixin<NormalizationStage> {
  std::string Name;
  bool Raw;
  NormalizationStage(StringRef N, bool R=false):Name(N.str()),Raw(R) {}
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &AM) {
    bool Enabled=!(Raw && Name=="ssa");
    auto &FAM=AM.getResult<FunctionAnalysisManagerModuleProxy>(M).getManager();
    if (Enabled) {
      if (Name=="naming") patchir::namingStage(M);
      else for (auto &F:M) if (!F.isDeclaration()) {
        if (Name=="ssa") {
          auto PA=SROAPass(SROAOptions::PreserveCFG).run(F,FAM);
          FAM.invalidate(F,PA);
          PA=PromotePass().run(F,FAM);
          FAM.invalidate(F,PA);
        } else if (Name=="expr") {
          patchir::expressionStage(F,!Raw);
        } else if (Name=="cfg") patchir::cfgStage(F,!Raw);
      }
      for (auto &F:M) FAM.invalidate(F,PreservedAnalyses::none());
    }
    if (verifyModule(M,&errs())) report_fatal_error("PatchIR stage verification failed");
    return Enabled ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
  static bool isRequired() {return true;}
};
struct PatchIRPass : PassInfoMixin<PatchIRPass> {
  std::string Mode;
  explicit PatchIRPass(StringRef S):Mode(S.str()) {}
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &AM) {
    if (verifyModule(M,&errs())) report_fatal_error("Invalid input module");
    auto Sources=patchir::capture(M);
    auto Input=patchir::inspectInput(M);
    if (Mode=="patchir-rename") {
      auto *Path=std::getenv("PATCHIR_RENAME");
      if (!Path) report_fatal_error("PATCHIR_RENAME is required");
      patchir::rename(M,Path);
    } else {
      StripDebugInfo(M);
      if (Mode!="patchir-emit") {
        ModulePassManager Pipeline;
        for (auto Stage:{"ssa","expr","cfg","naming"})
          Pipeline.addPass(NormalizationStage(Stage,Mode=="patchir-raw"));
        Pipeline.run(M,AM);
      }
    }
    M.setModuleIdentifier(""); M.setSourceFileName("");
    auto &FAM=AM.getResult<FunctionAnalysisManagerModuleProxy>(M).getManager();
    for (auto &F:M) FAM.invalidate(F,PreservedAnalyses::none());
    if (verifyModule(M,&errs())) report_fatal_error("PatchIR verification failed");
    const char *Out=std::getenv("PATCHIR_OUTPUT");
    patchir::writeModule(M,Out ? Out : "-");
    if (auto *Path=std::getenv("PATCHIR_ANALYSIS")) {
      std::error_code EC;
      raw_fd_ostream OS(Path,EC,sys::fs::OF_Text);
      if (EC) report_fatal_error(Twine("Cannot write analysis: ")+EC.message());
      auto Report=patchir::analyze(M,FAM,Sources,Mode!="patchir");
      Report["input_observations"]=std::move(Input);
      OS<<formatv("{0:2}\n",json::Value(std::move(Report)));
      OS.flush();
      if (OS.has_error()) report_fatal_error("Analysis write failed");
    }
    return PreservedAnalyses::none();
  }
  static bool isRequired() {return true;}
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"PatchIR","0.2.0",[](PassBuilder &PB) {
    PB.registerPipelineParsingCallback([](StringRef N,ModulePassManager &PM,
                                         ArrayRef<PassBuilder::PipelineElement>) {
      if (N!="patchir" && N!="patchir-raw" && N!="patchir-rename" && N!="patchir-emit") return false;
      PM.addPass(PatchIRPass(N));return true;
    });
  }};
}
