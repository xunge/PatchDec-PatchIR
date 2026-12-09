// Read-only LLVM18 DataLayout oracle. No normalization, optimization or matching.
#include "llvm/AsmParser/Parser.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <iostream>
using namespace llvm;
static std::string number(const APInt &V) { SmallString<40> S; V.toString(S,10,true); return std::string(S); }
int main(int argc,char **argv) {
  if(argc!=2) return 2;
  LLVMContext C; SMDiagnostic E;
  auto Original=parseIRFile(argv[1],E,C);
  if(!Original || verifyModule(*Original,&errs()) || Original->getDataLayoutStr().empty()) { errs()<<"missing valid module/DataLayout\n";return 2; }
  const DataLayout &DL=Original->getDataLayout();
  std::string Input((std::istreambuf_iterator<char>(std::cin)),std::istreambuf_iterator<char>());
  auto J=json::parse(Input);if(!J || !J->getAsObject())return 2;
  auto &Q=*J->getAsObject();auto Ty=Q.getString("source_type"),Base=Q.getString("base_type");auto *Idx=Q.getArray("indices");
  if(auto Name=Q.getString("global")) {
    auto *G=Original->getGlobalVariable(*Name,true);
    if(!G || !G->hasInitializer() || !G->getValueType()->isSized())return 2;
    auto *ST=dyn_cast<StructType>(G->getValueType());
    if(!ST || ST->isOpaque())return 2;
    auto *SL=DL.getStructLayout(ST);json::Array Fields;
    for(unsigned i=0;i<ST->getNumElements();++i) {
      auto *V=G->getInitializer()->getAggregateElement(i);
      if(!V || !ST->getElementType(i)->isPointerTy())return 2;
      auto *Ref=dyn_cast<GlobalValue>(V->stripPointerCasts());if(!Ref)return 2;
      Fields.push_back(json::Object{{"offset",(int64_t)SL->getElementOffset(i)},{"symbol",Ref->getName()}});
    }
    outs()<<json::Value(json::Object{{"llvm_major",18},{"layout",Original->getDataLayoutStr()},
      {"name",G->getName()},{"size",(int64_t)SL->getSizeInBytes()},{"initializer_references",std::move(Fields)}})<<"\n";
    return 0;
  }
  if(!Ty || !Base || !Idx || Idx->empty())return 2;
  std::string Args=Base->str()+" %base", Operands;std::vector<unsigned> Dynamic;
  for(unsigned i=0;i<Idx->size();++i) {
    auto *O=(*Idx)[i].getAsObject();if(!O)return 2;
    auto T=O->getString("type"),V=O->getString("value");if(!T || !V)return 2;
    std::string Value=V->str();
    if(Value[0]=='%') {Value="%idx"+std::to_string(i);Args+=", "+T->str()+" "+Value;Dynamic.push_back(i);}
    Operands+=", "+T->str()+" "+Value;
  }
  // Inline literal types only. Named model aliases are not assumed to be
  // original LLVM types; the Python caller preserves those GEPs unchanged.
  std::string IR="target datalayout = \""+Original->getDataLayoutStr()+"\"\ndefine "+Base->str()+" @probe("+Args+") {\n %q = getelementptr "+Ty->str()+", "+Base->str()+" %base"+Operands+"\n ret "+Base->str()+" %q\n}\n";
  LLVMContext ProbeContext;auto M=parseAssemblyString(IR,E,ProbeContext);
  if(!M || verifyModule(*M,&errs())) {E.print("lite-layout",errs());return 2;}
  auto *G=dyn_cast<GetElementPtrInst>(&*M->getFunction("probe")->begin()->begin());if(!G)return 2;
  if(DL.isNonIntegralPointerType(G->getType())) {errs()<<"non-integral pointer\n";return 2;}
  unsigned Bits=DL.getIndexTypeSizeInBits(G->getType());APInt Offset(Bits,0);MapVector<Value*,APInt> Terms;
  if(!G->collectOffset(DL,Bits,Terms,Offset)) {errs()<<"unsupported scalable or nonlinear offset\n";return 2;}
  // A flattened inbounds expression is permitted only for a single
  // nonzero contribution. This preserves intermediate signed-overflow poison.
  bool Safe=true; unsigned Nonzero=0;
  auto TI=gep_type_begin(G);
  for(unsigned O=1; O<G->getNumOperands(); ++O,++TI) {
    auto *CI=dyn_cast<ConstantInt>(G->getOperand(O));
    if(CI && CI->isZero())continue;
    if(auto *ST=TI.getStructTypeOrNull()) {
      if(!CI) {Safe=false;continue;}
      uint64_t Field=DL.getStructLayout(ST)->getElementOffset(CI->getZExtValue());
      if(Field) {++Nonzero; if(APInt(64,Field).getActiveBits()>=Bits)Safe=false;}
    } else {
      ++Nonzero;
      auto Size=DL.getTypeAllocSize(TI.getIndexedType());
      if(Size.isScalable() || APInt(64,Size.getFixedValue()).getActiveBits()>=Bits)Safe=false;
      if(!CI) {
        if(G->getOperand(O)->getType()->getIntegerBitWidth()>Bits)Safe=false;
      } else {
        APInt Index=CI->getValue();
        if(!Index.isSignedIntN(Bits))Safe=false;
        bool Overflow=false;
        Index.sextOrTrunc(Bits).smul_ov(APInt(Bits,Size.getFixedValue()),Overflow);
        if(Overflow)Safe=false;
      }
    }
  }
  Safe=Safe && Nonzero<=1;
  json::Array Coefficients;auto A=M->getFunction("probe")->arg_begin();++A;
  for(unsigned i:Dynamic) {auto It=Terms.find(&*A);APInt Coef=It==Terms.end()?APInt(Bits,0):It->second;
    Coefficients.push_back(json::Object{{"index",(int64_t)i},{"coefficient",number(Coef)}});++A;}
  std::string FieldOffset;
  if(auto *ST=dyn_cast<StructType>(G->getSourceElementType())) {
    if(G->getNumIndices()==2) {
      if(auto *Field=dyn_cast<ConstantInt>(G->getOperand(2))) {
        uint64_t F=Field->getZExtValue();
        if(F<ST->getNumElements())FieldOffset=std::to_string(DL.getStructLayout(ST)->getElementOffset(F));
      }
    }
  }
  outs()<<json::Value(json::Object{{"llvm_major",18},{"layout",Original->getDataLayoutStr()},
    {"address_space",(int64_t)G->getPointerAddressSpace()},{"pointer_bits",(int64_t)DL.getPointerSizeInBits(G->getPointerAddressSpace())},{"default_index_bits",(int64_t)DL.getIndexSizeInBits(0)},{"safe_single_inbounds",Safe},{"index_bits",(int64_t)Bits},{"offset",number(Offset)},{"struct_field_offset",FieldOffset},{"terms",std::move(Coefficients)}})<<"\n";
}
