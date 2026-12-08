; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct._ImageInfo = type { i32, i32, ptr, i32, i32, i32 }
%struct._Image = type { i32, i64, i64, %struct.anon, i32, i32, ptr, i64, i32, ptr, ptr, ptr, ptr }
%struct.anon = type { i32, i32 }
%struct._PixelPacket = type { i16, i16, i16, i16 }

@.str = private unnamed_addr constant [39 x i8] c"image_info != (const ImageInfo *) NULL\00", align 1
@.str.1 = private unnamed_addr constant [74 x i8] c"/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/after.c\00", align 1
@__PRETTY_FUNCTION__.ReadRLEImage = private unnamed_addr constant [56 x i8] c"Image *ReadRLEImage(const ImageInfo *, ExceptionInfo *)\00", align 1
@.str.2 = private unnamed_addr constant [41 x i8] c"image_info->signature == MagickSignature\00", align 1
@.str.3 = private unnamed_addr constant [3 x i8] c"%s\00", align 1
@.str.4 = private unnamed_addr constant [36 x i8] c"exception != (ExceptionInfo *) NULL\00", align 1
@.str.5 = private unnamed_addr constant [40 x i8] c"exception->signature == MagickSignature\00", align 1
@.str.6 = private unnamed_addr constant [3 x i8] c"R\CC\00", align 1
@.str.7 = private unnamed_addr constant [8 x i8] c"comment\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @ReadRLEImage], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal ptr @ReadRLEImage(ptr noundef %0, ptr noundef %1) #0 {
  %3 = alloca [12 x i8], align 1
  %4 = alloca i8, align 1
  %5 = alloca [256 x i8], align 16
  %6 = ptrtoint ptr %5 to i64
  call void @llvm.lifetime.start.p0(i64 12, ptr nonnull %3) #7
  call void @llvm.lifetime.start.p0(i64 1, ptr nonnull %4) #7
  call void @llvm.lifetime.start.p0(i64 256, ptr nonnull %5) #7
  %7 = icmp eq ptr %0, null
  br i1 %7, label %8, label %9

8:                                                ; preds = %2
  tail call void @__assert_fail(ptr noundef nonnull @.str, ptr noundef nonnull @.str.1, i32 noundef 192, ptr noundef nonnull @__PRETTY_FUNCTION__.ReadRLEImage) #8
  unreachable

9:                                                ; preds = %2
  %10 = load i32, ptr %0, align 8, !tbaa !5
  %11 = icmp eq i32 %10, 305419896
  br i1 %11, label %13, label %12

12:                                               ; preds = %9
  tail call void @__assert_fail(ptr noundef nonnull @.str.2, ptr noundef nonnull @.str.1, i32 noundef 193, ptr noundef nonnull @__PRETTY_FUNCTION__.ReadRLEImage) #8
  unreachable

13:                                               ; preds = %9
  %14 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 1
  %15 = load i32, ptr %14, align 4, !tbaa !11
  %16 = icmp eq i32 %15, 0
  br i1 %16, label %21, label %17

17:                                               ; preds = %13
  %18 = tail call ptr @GetMagickModule() #7
  %19 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 2
  %20 = load ptr, ptr %19, align 8, !tbaa !12
  tail call void (i32, ptr, ptr, ...) @LogMagickEvent(i32 noundef 1, ptr noundef %18, ptr noundef nonnull @.str.3, ptr noundef %20) #7
  br label %21

21:                                               ; preds = %17, %13
  %22 = icmp eq ptr %1, null
  br i1 %22, label %23, label %24

23:                                               ; preds = %21
  tail call void @__assert_fail(ptr noundef nonnull @.str.4, ptr noundef nonnull @.str.1, i32 noundef 197, ptr noundef nonnull @__PRETTY_FUNCTION__.ReadRLEImage) #8
  unreachable

24:                                               ; preds = %21
  %25 = load i32, ptr %1, align 4, !tbaa !13
  %26 = icmp eq i32 %25, 305419896
  br i1 %26, label %28, label %27

27:                                               ; preds = %24
  tail call void @__assert_fail(ptr noundef nonnull @.str.5, ptr noundef nonnull @.str.1, i32 noundef 198, ptr noundef nonnull @__PRETTY_FUNCTION__.ReadRLEImage) #8
  unreachable

28:                                               ; preds = %24
  %29 = tail call ptr @AcquireImage(ptr noundef nonnull %0) #7
  %30 = tail call i32 @OpenBlob(ptr noundef nonnull %0, ptr noundef %29, i32 noundef 1, ptr noundef nonnull %1) #7
  %31 = icmp eq i32 %30, 0
  br i1 %31, label %32, label %34

32:                                               ; preds = %28
  %33 = tail call ptr @DestroyImageList(ptr noundef %29) #7
  br label %922

34:                                               ; preds = %28
  %35 = call i64 @ReadBlob(ptr noundef %29, i64 noundef 2, ptr noundef nonnull %3) #7
  %36 = icmp eq i64 %35, 2
  br i1 %36, label %37, label %922

37:                                               ; preds = %34
  %38 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %39 = icmp eq i32 %38, 0
  br i1 %39, label %40, label %922

40:                                               ; preds = %37
  %41 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 3
  %42 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 4
  %43 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 5
  %44 = getelementptr i8, ptr %5, i64 -1
  br label %45

45:                                               ; preds = %40, %914
  %46 = phi ptr [ %915, %914 ], [ %29, %40 ]
  %47 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %48 = sext i16 %47 to i32
  %49 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 3
  store i32 %48, ptr %49, align 8, !tbaa !15
  %50 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %51 = sext i16 %50 to i32
  %52 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 3, i32 1
  store i32 %51, ptr %52, align 4, !tbaa !19
  %53 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %54 = sext i16 %53 to i64
  %55 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 1
  store i64 %54, ptr %55, align 8, !tbaa !20
  %56 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %57 = sext i16 %56 to i64
  %58 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 2
  store i64 %57, ptr %58, align 8, !tbaa !21
  %59 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %60 = and i32 %59, 4
  %61 = icmp ne i32 %60, 0
  %62 = lshr exact i32 %60, 2
  %63 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 4
  store i32 %62, ptr %63, align 8, !tbaa !22
  %64 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %65 = sext i32 %64 to i64
  %66 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %67 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %68 = sext i32 %67 to i64
  %69 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %70 = and i32 %69, 255
  %71 = icmp ugt i32 %70, 31
  br i1 %71, label %922, label %72

72:                                               ; preds = %45
  %73 = zext nneg i32 %70 to i64
  %74 = shl nuw nsw i64 1, %73
  %75 = and i32 %64, -3
  %76 = icmp eq i32 %75, 0
  br i1 %76, label %922, label %77

77:                                               ; preds = %72
  %78 = icmp ugt i32 %67, 254
  %79 = select i1 %61, i1 %78, i1 false
  %80 = icmp ne i32 %66, 8
  %81 = select i1 %79, i1 true, i1 %80
  br i1 %81, label %922, label %82

82:                                               ; preds = %77
  %83 = load i64, ptr %55, align 8, !tbaa !20
  %84 = icmp eq i64 %83, 0
  br i1 %84, label %922, label %85

85:                                               ; preds = %82
  %86 = and i32 %59, 2
  %87 = icmp eq i32 %86, 0
  %88 = icmp sgt i32 %64, 0
  br i1 %87, label %91, label %89

89:                                               ; preds = %85
  br i1 %88, label %90, label %94

90:                                               ; preds = %89
  call void @llvm.memset.p0.i64(ptr nonnull align 16 %5, i8 0, i64 %65, i1 false), !tbaa !23
  br label %94

91:                                               ; preds = %85
  br i1 %88, label %92, label %103

92:                                               ; preds = %91
  %93 = getelementptr i8, ptr %44, i64 %65
  br label %97

94:                                               ; preds = %90, %89
  %95 = phi i64 [ 0, %89 ], [ %65, %90 ]
  %96 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  br label %103

97:                                               ; preds = %92, %97
  %98 = phi ptr [ %101, %97 ], [ %5, %92 ]
  %99 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %100 = trunc i32 %99 to i8
  %101 = getelementptr inbounds i8, ptr %98, i64 1
  store i8 %100, ptr %98, align 1, !tbaa !23
  %102 = icmp eq ptr %98, %93
  br i1 %102, label %103, label %97, !llvm.loop !24

103:                                              ; preds = %97, %91, %94
  %104 = phi i64 [ %95, %94 ], [ 0, %91 ], [ %65, %97 ]
  %105 = and i64 %65, 1
  %106 = icmp eq i64 %105, 0
  br i1 %106, label %107, label %109

107:                                              ; preds = %103
  %108 = call i32 @ReadBlobByte(ptr noundef %46) #7
  br label %109

109:                                              ; preds = %107, %103
  %110 = call i32 @EOFBlob(ptr noundef %46) #7
  %111 = icmp eq i32 %110, 0
  br i1 %111, label %112, label %922

112:                                              ; preds = %109
  %113 = icmp eq i32 %67, 0
  br i1 %113, label %135, label %114

114:                                              ; preds = %112
  %115 = shl nuw nsw i64 3, %73
  %116 = call ptr @AcquireQuantumMemory(i64 noundef %68, i64 noundef %115) #7
  %117 = icmp eq ptr %116, null
  br i1 %117, label %922, label %118

118:                                              ; preds = %114
  %119 = icmp sgt i32 %67, 0
  br i1 %119, label %120, label %135

120:                                              ; preds = %118, %132
  %121 = phi ptr [ %129, %132 ], [ %116, %118 ]
  %122 = phi i64 [ %133, %132 ], [ 0, %118 ]
  br label %123

123:                                              ; preds = %120, %123
  %124 = phi i64 [ 0, %120 ], [ %130, %123 ]
  %125 = phi ptr [ %121, %120 ], [ %129, %123 ]
  %126 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %127 = call zeroext i16 @ScaleShortToQuantum(i16 noundef signext %126) #7
  %128 = trunc i16 %127 to i8
  %129 = getelementptr inbounds i8, ptr %125, i64 1
  store i8 %128, ptr %125, align 1, !tbaa !23
  %130 = add nuw nsw i64 %124, 1
  %131 = icmp eq i64 %130, %74
  br i1 %131, label %132, label %123, !llvm.loop !26

132:                                              ; preds = %123
  %133 = add nuw nsw i64 %122, 1
  %134 = icmp eq i64 %133, %68
  br i1 %134, label %135, label %120, !llvm.loop !27

135:                                              ; preds = %132, %118, %112
  %136 = phi i64 [ %104, %112 ], [ 0, %118 ], [ %68, %132 ]
  %137 = phi ptr [ null, %112 ], [ %116, %118 ], [ %116, %132 ]
  %138 = and i32 %59, 8
  %139 = icmp eq i32 %138, 0
  br i1 %139, label %157, label %140

140:                                              ; preds = %135
  %141 = call signext i16 @ReadBlobLSBShort(ptr noundef %46) #7
  %142 = sext i16 %141 to i64
  %143 = icmp eq i16 %141, 0
  br i1 %143, label %157, label %144

144:                                              ; preds = %140
  %145 = call ptr @AcquireQuantumMemory(i64 noundef %142, i64 noundef 1) #7
  %146 = icmp eq ptr %145, null
  br i1 %146, label %922, label %147

147:                                              ; preds = %144
  %148 = add nsw i64 %142, -1
  %149 = call i64 @ReadBlob(ptr noundef %46, i64 noundef %148, ptr noundef nonnull %145) #7
  %150 = getelementptr inbounds i8, ptr %145, i64 %148
  store i8 0, ptr %150, align 1, !tbaa !23
  %151 = call i32 @SetImageProperty(ptr noundef %46, ptr noundef nonnull @.str.7, ptr noundef nonnull %145) #7
  %152 = call ptr @DestroyString(ptr noundef nonnull %145) #7
  %153 = and i64 %142, 1
  %154 = icmp eq i64 %153, 0
  br i1 %154, label %155, label %157

155:                                              ; preds = %147
  %156 = call i32 @ReadBlobByte(ptr noundef %46) #7
  br label %157

157:                                              ; preds = %147, %155, %140, %135
  %158 = load i32, ptr %41, align 8, !tbaa !28
  %159 = icmp eq i32 %158, 0
  br i1 %159, label %170, label %160

160:                                              ; preds = %157
  %161 = load i32, ptr %42, align 4, !tbaa !29
  %162 = icmp eq i32 %161, 0
  br i1 %162, label %170, label %163

163:                                              ; preds = %160
  %164 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 5
  %165 = load i32, ptr %164, align 4, !tbaa !30
  %166 = load i32, ptr %43, align 8, !tbaa !31
  %167 = add i32 %161, -1
  %168 = add i32 %167, %166
  %169 = icmp ult i32 %165, %168
  br i1 %169, label %170, label %918

170:                                              ; preds = %163, %160, %157
  %171 = load i64, ptr %55, align 8, !tbaa !20
  %172 = load i64, ptr %58, align 8, !tbaa !21
  %173 = call i32 @SetImageExtent(ptr noundef %46, i64 noundef %171, i64 noundef %172) #7
  %174 = icmp eq i32 %173, 0
  br i1 %174, label %175, label %177

175:                                              ; preds = %170
  %176 = call ptr @DestroyImageList(ptr noundef nonnull %46) #7
  br label %922

177:                                              ; preds = %170
  %178 = load i32, ptr %63, align 8, !tbaa !22
  %179 = icmp ne i32 %178, 0
  %180 = zext i1 %179 to i64
  %181 = add nsw i64 %180, %65
  %182 = load i64, ptr %55, align 8, !tbaa !20
  %183 = load i64, ptr %58, align 8, !tbaa !21
  %184 = mul i64 %183, %182
  %185 = and i64 %181, 1
  %186 = add nsw i64 %185, %181
  %187 = call i64 @llvm.umax.i64(i64 %186, i64 4)
  %188 = mul i64 %187, %183
  %189 = call ptr @AcquireVirtualMemory(i64 noundef %182, i64 noundef %188) #7
  %190 = icmp eq ptr %189, null
  br i1 %190, label %922, label %191

191:                                              ; preds = %177
  %192 = load i64, ptr %55, align 8, !tbaa !20
  %193 = load i64, ptr %58, align 8, !tbaa !21
  %194 = mul i64 %192, %187
  %195 = mul i64 %194, %193
  %196 = call ptr @GetVirtualMemoryBlob(ptr noundef nonnull %189) #7
  %197 = and i32 %59, 3
  %198 = icmp eq i32 %197, 1
  br i1 %198, label %199, label %381

199:                                              ; preds = %191
  %200 = icmp sgt i64 %184, 0
  br i1 %200, label %201, label %381

201:                                              ; preds = %199
  %202 = icmp sgt i64 %181, 1
  %203 = icmp sgt i64 %181, 0
  %204 = call i64 @llvm.smax.i64(i64 %181, i64 2)
  %205 = add nsw i64 %204, -1
  %206 = add nsw i64 %204, -2
  %207 = add nsw i64 %65, %180
  %208 = add nsw i64 %65, -1
  %209 = add nsw i64 %208, %180
  %210 = icmp slt i64 %181, 33
  %211 = and i64 %205, -32
  %212 = icmp eq i64 %205, %211
  %213 = add nuw i64 %204, 7
  %214 = and i64 %213, 7
  %215 = icmp eq i64 %214, 0
  %216 = add nsw i64 %204, -9
  %217 = icmp ult i64 %181, 32
  %218 = and i64 %181, 9223372036854775776
  %219 = icmp eq i64 %181, %218
  %220 = and i64 %207, 7
  %221 = icmp eq i64 %220, 0
  br label %222

222:                                              ; preds = %201, %377
  %223 = phi ptr [ %196, %201 ], [ %378, %377 ]
  %224 = phi i64 [ 0, %201 ], [ %379, %377 ]
  %225 = ptrtoint ptr %223 to i64
  %226 = load i32, ptr %63, align 8, !tbaa !22
  %227 = icmp eq i32 %226, 0
  br i1 %227, label %265, label %228

228:                                              ; preds = %222
  br i1 %202, label %229, label %374

229:                                              ; preds = %228
  %230 = sub i64 %225, %6
  %231 = icmp ult i64 %230, 32
  %232 = select i1 %210, i1 true, i1 %231
  br i1 %232, label %246, label %233

233:                                              ; preds = %229
  %234 = getelementptr i8, ptr %223, i64 %211
  br label %235

235:                                              ; preds = %235, %233
  %236 = phi i64 [ 0, %233 ], [ %243, %235 ]
  %237 = getelementptr i8, ptr %223, i64 %236
  %238 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %236
  %239 = getelementptr inbounds i8, ptr %238, i64 16
  %240 = load <16 x i8>, ptr %238, align 16, !tbaa !23
  %241 = load <16 x i8>, ptr %239, align 16, !tbaa !23
  %242 = getelementptr i8, ptr %237, i64 16
  store <16 x i8> %240, ptr %237, align 1, !tbaa !23
  store <16 x i8> %241, ptr %242, align 1, !tbaa !23
  %243 = add nuw i64 %236, 32
  %244 = icmp eq i64 %243, %211
  br i1 %244, label %245, label %235, !llvm.loop !32

245:                                              ; preds = %235
  br i1 %212, label %374, label %246

246:                                              ; preds = %229, %245
  %247 = phi i64 [ 0, %229 ], [ %211, %245 ]
  %248 = phi ptr [ %223, %229 ], [ %234, %245 ]
  %249 = sub i64 %206, %247
  br i1 %215, label %260, label %250

250:                                              ; preds = %246, %250
  %251 = phi i64 [ %257, %250 ], [ %247, %246 ]
  %252 = phi ptr [ %256, %250 ], [ %248, %246 ]
  %253 = phi i64 [ %258, %250 ], [ 0, %246 ]
  %254 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %251
  %255 = load i8, ptr %254, align 1, !tbaa !23
  %256 = getelementptr inbounds i8, ptr %252, i64 1
  store i8 %255, ptr %252, align 1, !tbaa !23
  %257 = add nuw nsw i64 %251, 1
  %258 = add i64 %253, 1
  %259 = icmp eq i64 %258, %214
  br i1 %259, label %260, label %250, !llvm.loop !35

260:                                              ; preds = %250, %246
  %261 = phi ptr [ undef, %246 ], [ %256, %250 ]
  %262 = phi i64 [ %247, %246 ], [ %257, %250 ]
  %263 = phi ptr [ %248, %246 ], [ %256, %250 ]
  %264 = icmp ult i64 %249, 7
  br i1 %264, label %374, label %338

265:                                              ; preds = %222
  br i1 %203, label %266, label %377

266:                                              ; preds = %265
  %267 = sub i64 %225, %6
  %268 = icmp ult i64 %267, 32
  %269 = select i1 %217, i1 true, i1 %268
  br i1 %269, label %283, label %270

270:                                              ; preds = %266
  %271 = getelementptr i8, ptr %223, i64 %218
  br label %272

272:                                              ; preds = %272, %270
  %273 = phi i64 [ 0, %270 ], [ %280, %272 ]
  %274 = getelementptr i8, ptr %223, i64 %273
  %275 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %273
  %276 = getelementptr inbounds i8, ptr %275, i64 16
  %277 = load <16 x i8>, ptr %275, align 16, !tbaa !23
  %278 = load <16 x i8>, ptr %276, align 16, !tbaa !23
  %279 = getelementptr i8, ptr %274, i64 16
  store <16 x i8> %277, ptr %274, align 1, !tbaa !23
  store <16 x i8> %278, ptr %279, align 1, !tbaa !23
  %280 = add nuw i64 %273, 32
  %281 = icmp eq i64 %280, %218
  br i1 %281, label %282, label %272, !llvm.loop !37

282:                                              ; preds = %272
  br i1 %219, label %377, label %283

283:                                              ; preds = %266, %282
  %284 = phi i64 [ 0, %266 ], [ %218, %282 ]
  %285 = phi ptr [ %223, %266 ], [ %271, %282 ]
  %286 = sub i64 %209, %284
  br i1 %221, label %297, label %287

287:                                              ; preds = %283, %287
  %288 = phi i64 [ %294, %287 ], [ %284, %283 ]
  %289 = phi ptr [ %293, %287 ], [ %285, %283 ]
  %290 = phi i64 [ %295, %287 ], [ 0, %283 ]
  %291 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %288
  %292 = load i8, ptr %291, align 1, !tbaa !23
  %293 = getelementptr inbounds i8, ptr %289, i64 1
  store i8 %292, ptr %289, align 1, !tbaa !23
  %294 = add nuw nsw i64 %288, 1
  %295 = add i64 %290, 1
  %296 = icmp eq i64 %295, %220
  br i1 %296, label %297, label %287, !llvm.loop !38

297:                                              ; preds = %287, %283
  %298 = phi ptr [ undef, %283 ], [ %293, %287 ]
  %299 = phi i64 [ %284, %283 ], [ %294, %287 ]
  %300 = phi ptr [ %285, %283 ], [ %293, %287 ]
  %301 = icmp ult i64 %286, 7
  br i1 %301, label %377, label %302

302:                                              ; preds = %297, %302
  %303 = phi i64 [ %336, %302 ], [ %299, %297 ]
  %304 = phi ptr [ %335, %302 ], [ %300, %297 ]
  %305 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %303
  %306 = load i8, ptr %305, align 1, !tbaa !23
  %307 = getelementptr inbounds i8, ptr %304, i64 1
  store i8 %306, ptr %304, align 1, !tbaa !23
  %308 = add nuw nsw i64 %303, 1
  %309 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %308
  %310 = load i8, ptr %309, align 1, !tbaa !23
  %311 = getelementptr inbounds i8, ptr %304, i64 2
  store i8 %310, ptr %307, align 1, !tbaa !23
  %312 = add nuw nsw i64 %303, 2
  %313 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %312
  %314 = load i8, ptr %313, align 1, !tbaa !23
  %315 = getelementptr inbounds i8, ptr %304, i64 3
  store i8 %314, ptr %311, align 1, !tbaa !23
  %316 = add nuw nsw i64 %303, 3
  %317 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %316
  %318 = load i8, ptr %317, align 1, !tbaa !23
  %319 = getelementptr inbounds i8, ptr %304, i64 4
  store i8 %318, ptr %315, align 1, !tbaa !23
  %320 = add nuw nsw i64 %303, 4
  %321 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %320
  %322 = load i8, ptr %321, align 1, !tbaa !23
  %323 = getelementptr inbounds i8, ptr %304, i64 5
  store i8 %322, ptr %319, align 1, !tbaa !23
  %324 = add nuw nsw i64 %303, 5
  %325 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %324
  %326 = load i8, ptr %325, align 1, !tbaa !23
  %327 = getelementptr inbounds i8, ptr %304, i64 6
  store i8 %326, ptr %323, align 1, !tbaa !23
  %328 = add nuw nsw i64 %303, 6
  %329 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %328
  %330 = load i8, ptr %329, align 1, !tbaa !23
  %331 = getelementptr inbounds i8, ptr %304, i64 7
  store i8 %330, ptr %327, align 1, !tbaa !23
  %332 = add nuw nsw i64 %303, 7
  %333 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %332
  %334 = load i8, ptr %333, align 1, !tbaa !23
  %335 = getelementptr inbounds i8, ptr %304, i64 8
  store i8 %334, ptr %331, align 1, !tbaa !23
  %336 = add nuw nsw i64 %303, 8
  %337 = icmp eq i64 %336, %181
  br i1 %337, label %377, label %302, !llvm.loop !39

338:                                              ; preds = %260, %338
  %339 = phi i64 [ %372, %338 ], [ %262, %260 ]
  %340 = phi ptr [ %371, %338 ], [ %263, %260 ]
  %341 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %339
  %342 = load i8, ptr %341, align 1, !tbaa !23
  %343 = getelementptr inbounds i8, ptr %340, i64 1
  store i8 %342, ptr %340, align 1, !tbaa !23
  %344 = add nuw nsw i64 %339, 1
  %345 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %344
  %346 = load i8, ptr %345, align 1, !tbaa !23
  %347 = getelementptr inbounds i8, ptr %340, i64 2
  store i8 %346, ptr %343, align 1, !tbaa !23
  %348 = add nuw nsw i64 %339, 2
  %349 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %348
  %350 = load i8, ptr %349, align 1, !tbaa !23
  %351 = getelementptr inbounds i8, ptr %340, i64 3
  store i8 %350, ptr %347, align 1, !tbaa !23
  %352 = add nuw nsw i64 %339, 3
  %353 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %352
  %354 = load i8, ptr %353, align 1, !tbaa !23
  %355 = getelementptr inbounds i8, ptr %340, i64 4
  store i8 %354, ptr %351, align 1, !tbaa !23
  %356 = add nuw nsw i64 %339, 4
  %357 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %356
  %358 = load i8, ptr %357, align 1, !tbaa !23
  %359 = getelementptr inbounds i8, ptr %340, i64 5
  store i8 %358, ptr %355, align 1, !tbaa !23
  %360 = add nuw nsw i64 %339, 5
  %361 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %360
  %362 = load i8, ptr %361, align 1, !tbaa !23
  %363 = getelementptr inbounds i8, ptr %340, i64 6
  store i8 %362, ptr %359, align 1, !tbaa !23
  %364 = add nuw nsw i64 %339, 6
  %365 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %364
  %366 = load i8, ptr %365, align 1, !tbaa !23
  %367 = getelementptr inbounds i8, ptr %340, i64 7
  store i8 %366, ptr %363, align 1, !tbaa !23
  %368 = add nuw nsw i64 %339, 7
  %369 = getelementptr inbounds [256 x i8], ptr %5, i64 0, i64 %368
  %370 = load i8, ptr %369, align 1, !tbaa !23
  %371 = getelementptr inbounds i8, ptr %340, i64 8
  store i8 %370, ptr %367, align 1, !tbaa !23
  %372 = add nuw nsw i64 %339, 8
  %373 = icmp eq i64 %339, %216
  br i1 %373, label %374, label %338, !llvm.loop !40

374:                                              ; preds = %260, %338, %245, %228
  %375 = phi ptr [ %223, %228 ], [ %234, %245 ], [ %261, %260 ], [ %371, %338 ]
  %376 = getelementptr inbounds i8, ptr %375, i64 1
  store i8 0, ptr %375, align 1, !tbaa !23
  br label %377

377:                                              ; preds = %297, %302, %282, %265, %374
  %378 = phi ptr [ %376, %374 ], [ %223, %265 ], [ %271, %282 ], [ %298, %297 ], [ %335, %302 ]
  %379 = add nuw nsw i64 %224, 1
  %380 = icmp eq i64 %379, %184
  br i1 %380, label %381, label %222, !llvm.loop !41

381:                                              ; preds = %377, %199, %191
  %382 = phi i64 [ %136, %191 ], [ 0, %199 ], [ %184, %377 ]
  %383 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %384 = trunc i64 %181 to i8
  %385 = add i8 %384, -1
  br label %386

386:                                              ; preds = %561, %381
  %387 = phi i64 [ %382, %381 ], [ %562, %561 ]
  %388 = phi i64 [ 0, %381 ], [ %563, %561 ]
  %389 = phi i64 [ 0, %381 ], [ %564, %561 ]
  %390 = phi i8 [ 0, %381 ], [ %565, %561 ]
  %391 = phi i32 [ %383, %381 ], [ %566, %561 ]
  %392 = and i32 %391, 63
  switch i32 %392, label %561 [
    i32 1, label %393
    i32 2, label %404
    i32 3, label %410
    i32 5, label %421
    i32 6, label %479
  ]

393:                                              ; preds = %386
  %394 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %395 = and i32 %391, 64
  %396 = icmp eq i32 %395, 0
  br i1 %396, label %400, label %397

397:                                              ; preds = %393
  %398 = call signext i16 @ReadBlobLSBSignedShort(ptr noundef %46) #7
  %399 = sext i16 %398 to i32
  br label %400

400:                                              ; preds = %397, %393
  %401 = phi i32 [ %399, %397 ], [ %394, %393 ]
  %402 = sext i32 %401 to i64
  %403 = add nsw i64 %389, %402
  br label %561

404:                                              ; preds = %386
  %405 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %406 = trunc i32 %405 to i8
  %407 = and i32 %405, 255
  %408 = icmp eq i32 %407, 255
  %409 = select i1 %408, i8 %385, i8 %406
  br label %561

410:                                              ; preds = %386
  %411 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %412 = and i32 %391, 64
  %413 = icmp eq i32 %412, 0
  br i1 %413, label %417, label %414

414:                                              ; preds = %410
  %415 = call signext i16 @ReadBlobLSBSignedShort(ptr noundef %46) #7
  %416 = sext i16 %415 to i32
  br label %417

417:                                              ; preds = %414, %410
  %418 = phi i32 [ %416, %414 ], [ %411, %410 ]
  %419 = sext i32 %418 to i64
  %420 = add nsw i64 %388, %419
  br label %561

421:                                              ; preds = %386
  %422 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %423 = and i32 %391, 64
  %424 = icmp eq i32 %423, 0
  br i1 %424, label %428, label %425

425:                                              ; preds = %421
  %426 = call signext i16 @ReadBlobLSBSignedShort(ptr noundef %46) #7
  %427 = sext i16 %426 to i32
  br label %428

428:                                              ; preds = %425, %421
  %429 = phi i32 [ %427, %425 ], [ %422, %421 ]
  %430 = load i64, ptr %58, align 8, !tbaa !21
  %431 = xor i64 %389, -1
  %432 = add i64 %430, %431
  %433 = load i64, ptr %55, align 8, !tbaa !20
  %434 = mul i64 %432, %433
  %435 = add i64 %434, %388
  %436 = mul i64 %435, %181
  %437 = zext i8 %390 to i64
  %438 = add i64 %436, %437
  %439 = icmp slt i64 %438, 0
  br i1 %439, label %446, label %440

440:                                              ; preds = %428
  %441 = add nsw i32 %429, 1
  %442 = sext i32 %441 to i64
  %443 = mul nsw i64 %181, %442
  %444 = add i64 %438, %443
  %445 = icmp ugt i64 %444, %195
  br i1 %445, label %446, label %451

446:                                              ; preds = %440, %428
  br i1 %113, label %449, label %447

447:                                              ; preds = %446
  %448 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %449

449:                                              ; preds = %447, %446
  %450 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %922

451:                                              ; preds = %440
  %452 = icmp sgt i32 %429, -1
  br i1 %452, label %453, label %471

453:                                              ; preds = %451
  %454 = getelementptr inbounds i8, ptr %196, i64 %438
  br label %455

455:                                              ; preds = %453, %467
  %456 = phi ptr [ %468, %467 ], [ %454, %453 ]
  %457 = phi i64 [ %469, %467 ], [ 0, %453 ]
  %458 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  %459 = trunc i32 %458 to i8
  %460 = load i64, ptr %58, align 8, !tbaa !21
  %461 = icmp slt i64 %389, %460
  br i1 %461, label %462, label %467

462:                                              ; preds = %455
  %463 = add nsw i64 %457, %388
  %464 = load i64, ptr %55, align 8, !tbaa !20
  %465 = icmp slt i64 %463, %464
  br i1 %465, label %466, label %467

466:                                              ; preds = %462
  store i8 %459, ptr %456, align 1, !tbaa !23
  br label %467

467:                                              ; preds = %466, %462, %455
  %468 = getelementptr inbounds i8, ptr %456, i64 %181
  %469 = add nuw nsw i64 %457, 1
  %470 = icmp eq i64 %469, %442
  br i1 %470, label %471, label %455, !llvm.loop !42

471:                                              ; preds = %467, %451
  %472 = phi i64 [ 0, %451 ], [ %442, %467 ]
  %473 = and i32 %429, 1
  %474 = icmp eq i32 %473, 0
  br i1 %474, label %475, label %477

475:                                              ; preds = %471
  %476 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  br label %477

477:                                              ; preds = %475, %471
  %478 = add nsw i64 %388, %442
  br label %561

479:                                              ; preds = %386
  %480 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %481 = and i32 %391, 64
  %482 = icmp eq i32 %481, 0
  br i1 %482, label %486, label %483

483:                                              ; preds = %479
  %484 = call signext i16 @ReadBlobLSBSignedShort(ptr noundef %46) #7
  %485 = sext i16 %484 to i32
  br label %486

486:                                              ; preds = %483, %479
  %487 = phi i32 [ %485, %483 ], [ %480, %479 ]
  %488 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %489 = trunc i32 %488 to i8
  %490 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %491 = load i64, ptr %58, align 8, !tbaa !21
  %492 = xor i64 %389, -1
  %493 = add i64 %491, %492
  %494 = load i64, ptr %55, align 8, !tbaa !20
  %495 = mul i64 %493, %494
  %496 = add i64 %495, %388
  %497 = mul i64 %496, %181
  %498 = zext i8 %390 to i64
  %499 = add i64 %497, %498
  %500 = icmp slt i64 %499, 0
  br i1 %500, label %507, label %501

501:                                              ; preds = %486
  %502 = add nsw i32 %487, 1
  %503 = sext i32 %502 to i64
  %504 = mul nsw i64 %181, %503
  %505 = add i64 %499, %504
  %506 = icmp ugt i64 %505, %195
  br i1 %506, label %507, label %512

507:                                              ; preds = %501, %486
  br i1 %113, label %510, label %508

508:                                              ; preds = %507
  %509 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %510

510:                                              ; preds = %508, %507
  %511 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %922

512:                                              ; preds = %501
  %513 = icmp sgt i32 %487, -1
  br i1 %513, label %514, label %558

514:                                              ; preds = %512
  %515 = getelementptr inbounds i8, ptr %196, i64 %499
  %516 = and i64 %503, 1
  %517 = icmp eq i32 %487, 0
  br i1 %517, label %546, label %518

518:                                              ; preds = %514
  %519 = and i64 %503, 2147483646
  br label %520

520:                                              ; preds = %541, %518
  %521 = phi ptr [ %515, %518 ], [ %542, %541 ]
  %522 = phi i64 [ 0, %518 ], [ %543, %541 ]
  %523 = phi i64 [ 0, %518 ], [ %544, %541 ]
  %524 = load i64, ptr %58, align 8, !tbaa !21
  %525 = icmp slt i64 %389, %524
  br i1 %525, label %526, label %531

526:                                              ; preds = %520
  %527 = add nsw i64 %522, %388
  %528 = load i64, ptr %55, align 8, !tbaa !20
  %529 = icmp slt i64 %527, %528
  br i1 %529, label %530, label %531

530:                                              ; preds = %526
  store i8 %489, ptr %521, align 1, !tbaa !23
  br label %531

531:                                              ; preds = %530, %526, %520
  %532 = getelementptr inbounds i8, ptr %521, i64 %181
  %533 = load i64, ptr %58, align 8, !tbaa !21
  %534 = icmp slt i64 %389, %533
  br i1 %534, label %535, label %541

535:                                              ; preds = %531
  %536 = or disjoint i64 %522, 1
  %537 = add nsw i64 %536, %388
  %538 = load i64, ptr %55, align 8, !tbaa !20
  %539 = icmp slt i64 %537, %538
  br i1 %539, label %540, label %541

540:                                              ; preds = %535
  store i8 %489, ptr %532, align 1, !tbaa !23
  br label %541

541:                                              ; preds = %540, %535, %531
  %542 = getelementptr inbounds i8, ptr %532, i64 %181
  %543 = add nuw nsw i64 %522, 2
  %544 = add i64 %523, 2
  %545 = icmp eq i64 %544, %519
  br i1 %545, label %546, label %520, !llvm.loop !43

546:                                              ; preds = %541, %514
  %547 = phi ptr [ %515, %514 ], [ %542, %541 ]
  %548 = phi i64 [ 0, %514 ], [ %543, %541 ]
  %549 = icmp eq i64 %516, 0
  br i1 %549, label %558, label %550

550:                                              ; preds = %546
  %551 = load i64, ptr %58, align 8, !tbaa !21
  %552 = icmp slt i64 %389, %551
  br i1 %552, label %553, label %558

553:                                              ; preds = %550
  %554 = add nsw i64 %548, %388
  %555 = load i64, ptr %55, align 8, !tbaa !20
  %556 = icmp slt i64 %554, %555
  br i1 %556, label %557, label %558

557:                                              ; preds = %553
  store i8 %489, ptr %547, align 1, !tbaa !23
  br label %558

558:                                              ; preds = %546, %557, %553, %550, %512
  %559 = phi i64 [ 0, %512 ], [ %503, %550 ], [ %503, %553 ], [ %503, %557 ], [ %503, %546 ]
  %560 = add nsw i64 %388, %503
  br label %561

561:                                              ; preds = %386, %558, %477, %417, %404, %400
  %562 = phi i64 [ %387, %386 ], [ %559, %558 ], [ %472, %477 ], [ %387, %417 ], [ %387, %404 ], [ %387, %400 ]
  %563 = phi i64 [ %388, %386 ], [ %560, %558 ], [ %478, %477 ], [ %420, %417 ], [ 0, %404 ], [ 0, %400 ]
  %564 = phi i64 [ %389, %386 ], [ %389, %558 ], [ %389, %477 ], [ %389, %417 ], [ %389, %404 ], [ %403, %400 ]
  %565 = phi i8 [ %390, %386 ], [ %390, %558 ], [ %390, %477 ], [ %390, %417 ], [ %409, %404 ], [ %390, %400 ]
  %566 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %567 = and i32 %566, 63
  %568 = icmp ne i32 %567, 7
  %569 = icmp ne i32 %566, -1
  %570 = and i1 %569, %568
  br i1 %570, label %386, label %571, !llvm.loop !44

571:                                              ; preds = %561
  br i1 %113, label %639, label %572

572:                                              ; preds = %571
  %573 = trunc i64 %74 to i32
  %574 = add i32 %573, -1
  %575 = icmp eq i32 %67, 1
  br i1 %575, label %576, label %595

576:                                              ; preds = %572
  %577 = icmp sgt i64 %184, 0
  br i1 %577, label %578, label %630

578:                                              ; preds = %576, %587
  %579 = phi ptr [ %592, %587 ], [ %196, %576 ]
  %580 = phi i64 [ %593, %587 ], [ 0, %576 ]
  %581 = load i8, ptr %579, align 1, !tbaa !23
  %582 = zext i8 %581 to i32
  %583 = and i32 %574, %582
  %584 = zext nneg i32 %583 to i64
  %585 = call i32 @IsValidColormapIndex(ptr noundef %46, i64 noundef %584, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %586 = icmp eq i32 %585, 0
  br i1 %586, label %630, label %587

587:                                              ; preds = %578
  %588 = load i8, ptr %4, align 1, !tbaa !23
  %589 = zext i8 %588 to i64
  %590 = getelementptr inbounds i8, ptr %137, i64 %589
  %591 = load i8, ptr %590, align 1, !tbaa !23
  store i8 %591, ptr %579, align 1, !tbaa !23
  %592 = getelementptr inbounds i8, ptr %579, i64 1
  %593 = add nuw nsw i64 %580, 1
  %594 = icmp eq i64 %593, %184
  br i1 %594, label %630, label %578, !llvm.loop !45

595:                                              ; preds = %572
  %596 = icmp ugt i64 %181, 2
  %597 = icmp ugt i32 %67, 2
  %598 = select i1 %596, i1 %597, i1 false
  br i1 %598, label %599, label %630

599:                                              ; preds = %595
  %600 = icmp sgt i64 %184, 0
  br i1 %600, label %601, label %630

601:                                              ; preds = %599
  %602 = icmp sgt i64 %181, 0
  br label %603

603:                                              ; preds = %601, %625
  %604 = phi ptr [ %196, %601 ], [ %626, %625 ]
  %605 = phi i64 [ 0, %601 ], [ %628, %625 ]
  br i1 %602, label %606, label %625

606:                                              ; preds = %603, %617
  %607 = phi i64 [ %623, %617 ], [ 0, %603 ]
  %608 = phi ptr [ %622, %617 ], [ %604, %603 ]
  %609 = shl i64 %607, %73
  %610 = load i8, ptr %608, align 1, !tbaa !23
  %611 = zext i8 %610 to i32
  %612 = and i32 %574, %611
  %613 = zext nneg i32 %612 to i64
  %614 = add i64 %609, %613
  %615 = call i32 @IsValidColormapIndex(ptr noundef %46, i64 noundef %614, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %616 = icmp eq i32 %615, 0
  br i1 %616, label %625, label %617

617:                                              ; preds = %606
  %618 = load i8, ptr %4, align 1, !tbaa !23
  %619 = zext i8 %618 to i64
  %620 = getelementptr inbounds i8, ptr %137, i64 %619
  %621 = load i8, ptr %620, align 1, !tbaa !23
  store i8 %621, ptr %608, align 1, !tbaa !23
  %622 = getelementptr inbounds i8, ptr %608, i64 1
  %623 = add nuw nsw i64 %607, 1
  %624 = icmp eq i64 %623, %181
  br i1 %624, label %625, label %606, !llvm.loop !46

625:                                              ; preds = %606, %617, %603
  %626 = phi ptr [ %604, %603 ], [ %622, %617 ], [ %608, %606 ]
  %627 = phi i64 [ 0, %603 ], [ %181, %617 ], [ %607, %606 ]
  %628 = add nuw nsw i64 %605, 1
  %629 = icmp eq i64 %628, %184
  br i1 %629, label %630, label %603, !llvm.loop !47

630:                                              ; preds = %625, %578, %587, %599, %576, %595
  %631 = phi i64 [ %562, %595 ], [ 0, %576 ], [ 0, %599 ], [ %580, %578 ], [ %184, %587 ], [ %184, %625 ]
  %632 = phi i64 [ %181, %595 ], [ %181, %576 ], [ %181, %599 ], [ %181, %587 ], [ %181, %578 ], [ %627, %625 ]
  %633 = icmp slt i64 %631, %184
  %634 = icmp slt i64 %632, %181
  %635 = select i1 %633, i1 true, i1 %634
  br i1 %635, label %636, label %639

636:                                              ; preds = %630
  %637 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  %638 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %922

639:                                              ; preds = %630, %571
  %640 = icmp ugt i64 %181, 2
  br i1 %640, label %641, label %695

641:                                              ; preds = %639
  %642 = load i64, ptr %58, align 8, !tbaa !21
  %643 = icmp sgt i64 %642, 0
  br i1 %643, label %644, label %879

644:                                              ; preds = %641
  %645 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %646

646:                                              ; preds = %644, %691
  %647 = phi i64 [ 0, %644 ], [ %692, %691 ]
  %648 = phi ptr [ %196, %644 ], [ %681, %691 ]
  %649 = load i64, ptr %55, align 8, !tbaa !20
  %650 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %647, i64 noundef %649, i64 noundef 1, ptr noundef nonnull %1) #7
  %651 = icmp eq ptr %650, null
  br i1 %651, label %879, label %652

652:                                              ; preds = %646
  %653 = load i64, ptr %55, align 8, !tbaa !20
  %654 = icmp sgt i64 %653, 0
  br i1 %654, label %655, label %680

655:                                              ; preds = %652, %674
  %656 = phi i64 [ %677, %674 ], [ 0, %652 ]
  %657 = phi ptr [ %676, %674 ], [ %650, %652 ]
  %658 = phi ptr [ %675, %674 ], [ %648, %652 ]
  %659 = getelementptr inbounds i8, ptr %658, i64 1
  %660 = load i8, ptr %658, align 1, !tbaa !23
  %661 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %660) #7
  call void @SetPixelRed(ptr noundef nonnull %657, i16 noundef zeroext %661) #7
  %662 = getelementptr inbounds i8, ptr %658, i64 2
  %663 = load i8, ptr %659, align 1, !tbaa !23
  %664 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %663) #7
  call void @SetPixelGreen(ptr noundef nonnull %657, i16 noundef zeroext %664) #7
  %665 = getelementptr inbounds i8, ptr %658, i64 3
  %666 = load i8, ptr %662, align 1, !tbaa !23
  %667 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %666) #7
  call void @SetPixelBlue(ptr noundef nonnull %657, i16 noundef zeroext %667) #7
  %668 = load i32, ptr %63, align 8, !tbaa !22
  %669 = icmp eq i32 %668, 0
  br i1 %669, label %674, label %670

670:                                              ; preds = %655
  %671 = getelementptr inbounds i8, ptr %658, i64 4
  %672 = load i8, ptr %665, align 1, !tbaa !23
  %673 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %672) #7
  call void @SetPixelAlpha(ptr noundef nonnull %657, i16 noundef zeroext %673) #7
  br label %674

674:                                              ; preds = %670, %655
  %675 = phi ptr [ %671, %670 ], [ %665, %655 ]
  %676 = getelementptr inbounds %struct._PixelPacket, ptr %657, i64 1
  %677 = add nuw nsw i64 %656, 1
  %678 = load i64, ptr %55, align 8, !tbaa !20
  %679 = icmp slt i64 %677, %678
  br i1 %679, label %655, label %680, !llvm.loop !48

680:                                              ; preds = %674, %652
  %681 = phi ptr [ %648, %652 ], [ %675, %674 ]
  %682 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %683 = icmp eq i32 %682, 0
  br i1 %683, label %879, label %684

684:                                              ; preds = %680
  %685 = load ptr, ptr %645, align 8, !tbaa !49
  %686 = icmp eq ptr %685, null
  br i1 %686, label %687, label %691

687:                                              ; preds = %684
  %688 = load i64, ptr %58, align 8, !tbaa !21
  %689 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %647, i64 noundef %688) #7
  %690 = icmp eq i32 %689, 0
  br i1 %690, label %879, label %691

691:                                              ; preds = %684, %687
  %692 = add nuw nsw i64 %647, 1
  %693 = load i64, ptr %58, align 8, !tbaa !21
  %694 = icmp slt i64 %692, %693
  br i1 %694, label %646, label %879, !llvm.loop !50

695:                                              ; preds = %639
  %696 = select i1 %113, i64 256, i64 %74
  %697 = call i32 @AcquireImageColormap(ptr noundef %46, i64 noundef %696) #7
  %698 = icmp eq i32 %697, 0
  br i1 %698, label %922, label %699

699:                                              ; preds = %695
  switch i32 %67, label %706 [
    i32 1, label %700
    i32 0, label %749
  ]

700:                                              ; preds = %699
  %701 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  %702 = load i64, ptr %701, align 8, !tbaa !51
  %703 = icmp sgt i64 %702, 0
  br i1 %703, label %704, label %749

704:                                              ; preds = %700
  %705 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  br label %713

706:                                              ; preds = %699
  %707 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  %708 = load i64, ptr %707, align 8, !tbaa !51
  %709 = icmp sgt i64 %708, 0
  br i1 %709, label %710, label %749

710:                                              ; preds = %706
  %711 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %712 = shl nuw nsw i64 2, %73
  br label %728

713:                                              ; preds = %704, %713
  %714 = phi i64 [ 0, %704 ], [ %725, %713 ]
  %715 = trunc i64 %714 to i8
  %716 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %715) #7
  %717 = load ptr, ptr %705, align 8, !tbaa !52
  %718 = getelementptr inbounds %struct._PixelPacket, ptr %717, i64 %714
  store i16 %716, ptr %718, align 2, !tbaa !53
  %719 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %715) #7
  %720 = load ptr, ptr %705, align 8, !tbaa !52
  %721 = getelementptr inbounds %struct._PixelPacket, ptr %720, i64 %714, i32 1
  store i16 %719, ptr %721, align 2, !tbaa !56
  %722 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %715) #7
  %723 = load ptr, ptr %705, align 8, !tbaa !52
  %724 = getelementptr inbounds %struct._PixelPacket, ptr %723, i64 %714, i32 2
  store i16 %722, ptr %724, align 2, !tbaa !57
  %725 = add nuw nsw i64 %714, 1
  %726 = load i64, ptr %701, align 8, !tbaa !51
  %727 = icmp slt i64 %725, %726
  br i1 %727, label %713, label %749, !llvm.loop !58

728:                                              ; preds = %710, %728
  %729 = phi ptr [ %137, %710 ], [ %745, %728 ]
  %730 = phi i64 [ 0, %710 ], [ %746, %728 ]
  %731 = load i8, ptr %729, align 1, !tbaa !23
  %732 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %731) #7
  %733 = load ptr, ptr %711, align 8, !tbaa !52
  %734 = getelementptr inbounds %struct._PixelPacket, ptr %733, i64 %730
  store i16 %732, ptr %734, align 2, !tbaa !53
  %735 = getelementptr inbounds i8, ptr %729, i64 %696
  %736 = load i8, ptr %735, align 1, !tbaa !23
  %737 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %736) #7
  %738 = load ptr, ptr %711, align 8, !tbaa !52
  %739 = getelementptr inbounds %struct._PixelPacket, ptr %738, i64 %730, i32 1
  store i16 %737, ptr %739, align 2, !tbaa !56
  %740 = getelementptr inbounds i8, ptr %729, i64 %712
  %741 = load i8, ptr %740, align 1, !tbaa !23
  %742 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %741) #7
  %743 = load ptr, ptr %711, align 8, !tbaa !52
  %744 = getelementptr inbounds %struct._PixelPacket, ptr %743, i64 %730, i32 2
  store i16 %742, ptr %744, align 2, !tbaa !57
  %745 = getelementptr inbounds i8, ptr %729, i64 1
  %746 = add nuw nsw i64 %730, 1
  %747 = load i64, ptr %707, align 8, !tbaa !51
  %748 = icmp slt i64 %746, %747
  br i1 %748, label %728, label %749, !llvm.loop !59

749:                                              ; preds = %713, %728, %700, %706, %699
  %750 = load i32, ptr %63, align 8, !tbaa !22
  %751 = icmp eq i32 %750, 0
  %752 = load i64, ptr %58, align 8, !tbaa !21
  %753 = icmp sgt i64 %752, 0
  br i1 %751, label %758, label %754

754:                                              ; preds = %749
  br i1 %753, label %755, label %873

755:                                              ; preds = %754
  %756 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %757 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %797

758:                                              ; preds = %749
  br i1 %753, label %759, label %795

759:                                              ; preds = %758
  %760 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %761

761:                                              ; preds = %759, %791
  %762 = phi i64 [ 0, %759 ], [ %792, %791 ]
  %763 = phi ptr [ %196, %759 ], [ %781, %791 ]
  %764 = load i64, ptr %55, align 8, !tbaa !20
  %765 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %762, i64 noundef %764, i64 noundef 1, ptr noundef nonnull %1) #7
  %766 = icmp eq ptr %765, null
  br i1 %766, label %795, label %767

767:                                              ; preds = %761
  %768 = call ptr @GetAuthenticIndexQueue(ptr noundef nonnull %46) #7
  %769 = load i64, ptr %55, align 8, !tbaa !20
  %770 = icmp sgt i64 %769, 0
  br i1 %770, label %771, label %780

771:                                              ; preds = %767, %771
  %772 = phi i64 [ %777, %771 ], [ 0, %767 ]
  %773 = phi ptr [ %775, %771 ], [ %763, %767 ]
  %774 = getelementptr inbounds i8, ptr %768, i64 %772
  %775 = getelementptr inbounds i8, ptr %773, i64 1
  %776 = load i8, ptr %773, align 1, !tbaa !23
  call void @SetPixelIndex(ptr noundef %774, i8 noundef zeroext %776) #7
  %777 = add nuw nsw i64 %772, 1
  %778 = load i64, ptr %55, align 8, !tbaa !20
  %779 = icmp slt i64 %777, %778
  br i1 %779, label %771, label %780, !llvm.loop !60

780:                                              ; preds = %771, %767
  %781 = phi ptr [ %763, %767 ], [ %775, %771 ]
  %782 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %783 = icmp eq i32 %782, 0
  br i1 %783, label %795, label %784

784:                                              ; preds = %780
  %785 = load ptr, ptr %760, align 8, !tbaa !49
  %786 = icmp eq ptr %785, null
  br i1 %786, label %787, label %791

787:                                              ; preds = %784
  %788 = load i64, ptr %58, align 8, !tbaa !21
  %789 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %762, i64 noundef %788) #7
  %790 = icmp eq i32 %789, 0
  br i1 %790, label %795, label %791

791:                                              ; preds = %784, %787
  %792 = add nuw nsw i64 %762, 1
  %793 = load i64, ptr %58, align 8, !tbaa !21
  %794 = icmp slt i64 %792, %793
  br i1 %794, label %761, label %795, !llvm.loop !61

795:                                              ; preds = %791, %761, %780, %787, %758
  %796 = call i32 @SyncImage(ptr noundef nonnull %46) #7
  br label %879

797:                                              ; preds = %755, %869
  %798 = phi i64 [ 0, %755 ], [ %870, %869 ]
  %799 = phi ptr [ %196, %755 ], [ %857, %869 ]
  %800 = load i64, ptr %55, align 8, !tbaa !20
  %801 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %798, i64 noundef %800, i64 noundef 1, ptr noundef nonnull %1) #7
  %802 = icmp eq ptr %801, null
  br i1 %802, label %873, label %803

803:                                              ; preds = %797
  %804 = load i64, ptr %55, align 8, !tbaa !20
  %805 = icmp sgt i64 %804, 0
  br i1 %805, label %806, label %854

806:                                              ; preds = %803, %837
  %807 = phi i64 [ %847, %837 ], [ 0, %803 ]
  %808 = phi ptr [ %846, %837 ], [ %801, %803 ]
  %809 = phi ptr [ %843, %837 ], [ %799, %803 ]
  %810 = getelementptr inbounds i8, ptr %809, i64 1
  %811 = load i8, ptr %809, align 1, !tbaa !23
  %812 = zext i8 %811 to i64
  %813 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %812, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %814 = icmp eq i32 %813, 0
  br i1 %814, label %850, label %815

815:                                              ; preds = %806
  %816 = load ptr, ptr %756, align 8, !tbaa !52
  %817 = load i8, ptr %4, align 1, !tbaa !23
  %818 = zext i8 %817 to i64
  %819 = getelementptr inbounds %struct._PixelPacket, ptr %816, i64 %818
  %820 = load i16, ptr %819, align 2, !tbaa !53
  call void @SetPixelRed(ptr noundef nonnull %808, i16 noundef zeroext %820) #7
  %821 = getelementptr inbounds i8, ptr %809, i64 2
  %822 = load i8, ptr %810, align 1, !tbaa !23
  %823 = zext i8 %822 to i64
  %824 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %823, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %825 = icmp eq i32 %824, 0
  br i1 %825, label %850, label %826

826:                                              ; preds = %815
  %827 = load ptr, ptr %756, align 8, !tbaa !52
  %828 = load i8, ptr %4, align 1, !tbaa !23
  %829 = zext i8 %828 to i64
  %830 = getelementptr inbounds %struct._PixelPacket, ptr %827, i64 %829, i32 1
  %831 = load i16, ptr %830, align 2, !tbaa !56
  call void @SetPixelGreen(ptr noundef nonnull %808, i16 noundef zeroext %831) #7
  %832 = getelementptr inbounds i8, ptr %809, i64 3
  %833 = load i8, ptr %821, align 1, !tbaa !23
  %834 = zext i8 %833 to i64
  %835 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %834, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %836 = icmp eq i32 %835, 0
  br i1 %836, label %850, label %837

837:                                              ; preds = %826
  %838 = load ptr, ptr %756, align 8, !tbaa !52
  %839 = load i8, ptr %4, align 1, !tbaa !23
  %840 = zext i8 %839 to i64
  %841 = getelementptr inbounds %struct._PixelPacket, ptr %838, i64 %840, i32 2
  %842 = load i16, ptr %841, align 2, !tbaa !57
  call void @SetPixelBlue(ptr noundef nonnull %808, i16 noundef zeroext %842) #7
  %843 = getelementptr inbounds i8, ptr %809, i64 4
  %844 = load i8, ptr %832, align 1, !tbaa !23
  %845 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %844) #7
  call void @SetPixelAlpha(ptr noundef nonnull %808, i16 noundef zeroext %845) #7
  %846 = getelementptr inbounds %struct._PixelPacket, ptr %808, i64 1
  %847 = add nuw nsw i64 %807, 1
  %848 = load i64, ptr %55, align 8, !tbaa !20
  %849 = icmp slt i64 %847, %848
  br i1 %849, label %806, label %850, !llvm.loop !62

850:                                              ; preds = %826, %815, %806, %837
  %851 = phi i64 [ %847, %837 ], [ %807, %806 ], [ %807, %815 ], [ %807, %826 ]
  %852 = phi ptr [ %843, %837 ], [ %810, %806 ], [ %821, %815 ], [ %832, %826 ]
  %853 = load i64, ptr %55, align 8, !tbaa !20
  br label %854

854:                                              ; preds = %850, %803
  %855 = phi i64 [ %804, %803 ], [ %853, %850 ]
  %856 = phi i64 [ 0, %803 ], [ %851, %850 ]
  %857 = phi ptr [ %799, %803 ], [ %852, %850 ]
  %858 = icmp slt i64 %856, %855
  br i1 %858, label %873, label %859

859:                                              ; preds = %854
  %860 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %861 = icmp eq i32 %860, 0
  br i1 %861, label %873, label %862

862:                                              ; preds = %859
  %863 = load ptr, ptr %757, align 8, !tbaa !49
  %864 = icmp eq ptr %863, null
  br i1 %864, label %865, label %869

865:                                              ; preds = %862
  %866 = load i64, ptr %58, align 8, !tbaa !21
  %867 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %798, i64 noundef %866) #7
  %868 = icmp eq i32 %867, 0
  br i1 %868, label %873, label %869

869:                                              ; preds = %862, %865
  %870 = add nuw nsw i64 %798, 1
  %871 = load i64, ptr %58, align 8, !tbaa !21
  %872 = icmp slt i64 %870, %871
  br i1 %872, label %797, label %873, !llvm.loop !63

873:                                              ; preds = %869, %797, %854, %859, %865, %754
  %874 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %875 = load ptr, ptr %874, align 8, !tbaa !52
  %876 = call ptr @RelinquishMagickMemory(ptr noundef %875) #7
  store ptr %876, ptr %874, align 8, !tbaa !52
  %877 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 8
  store i32 1, ptr %877, align 8, !tbaa !64
  %878 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  store i64 0, ptr %878, align 8, !tbaa !51
  br label %879

879:                                              ; preds = %687, %680, %646, %691, %641, %795, %873
  br i1 %113, label %882, label %880

880:                                              ; preds = %879
  %881 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %882

882:                                              ; preds = %880, %879
  %883 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  %884 = call i32 @EOFBlob(ptr noundef nonnull %46) #7
  %885 = icmp eq i32 %884, 0
  br i1 %885, label %886, label %922

886:                                              ; preds = %882
  %887 = load i32, ptr %42, align 4, !tbaa !29
  %888 = icmp eq i32 %887, 0
  br i1 %888, label %896, label %889

889:                                              ; preds = %886
  %890 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 5
  %891 = load i32, ptr %890, align 4, !tbaa !30
  %892 = load i32, ptr %43, align 8, !tbaa !31
  %893 = add i32 %887, -1
  %894 = add i32 %893, %892
  %895 = icmp ult i32 %891, %894
  br i1 %895, label %896, label %918

896:                                              ; preds = %889, %886
  %897 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  %898 = call i64 @ReadBlob(ptr noundef nonnull %46, i64 noundef 2, ptr noundef nonnull %3) #7
  %899 = icmp eq i64 %898, 0
  br i1 %899, label %918, label %900

900:                                              ; preds = %896
  %901 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %902 = icmp eq i32 %901, 0
  br i1 %902, label %903, label %914

903:                                              ; preds = %900
  call void @AcquireNextImage(ptr noundef nonnull %0, ptr noundef nonnull %46) #7
  %904 = call ptr @GetNextImageInList(ptr noundef nonnull %46) #7
  %905 = icmp eq ptr %904, null
  br i1 %905, label %906, label %908

906:                                              ; preds = %903
  %907 = call ptr @DestroyImageList(ptr noundef nonnull %46) #7
  br label %922

908:                                              ; preds = %903
  %909 = call ptr @SyncNextImageInList(ptr noundef nonnull %46) #7
  %910 = call i64 @TellBlob(ptr noundef %909) #7
  %911 = call i64 @GetBlobSize(ptr noundef %909) #7
  %912 = call i32 @SetImageProgress(ptr noundef %909, i32 noundef 2, i64 noundef %910, i64 noundef %911) #7
  %913 = icmp eq i32 %912, 0
  br i1 %913, label %918, label %914

914:                                              ; preds = %900, %908
  %915 = phi ptr [ %909, %908 ], [ %46, %900 ]
  %916 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %917 = icmp eq i32 %916, 0
  br i1 %917, label %45, label %918, !llvm.loop !65

918:                                              ; preds = %896, %908, %889, %163, %914
  %919 = phi ptr [ %46, %163 ], [ %46, %889 ], [ %915, %914 ], [ %909, %908 ], [ %46, %896 ]
  %920 = call i32 @CloseBlob(ptr noundef %919) #7
  %921 = call ptr @GetFirstImageInList(ptr noundef %919) #7
  br label %922

922:                                              ; preds = %144, %882, %695, %177, %114, %109, %72, %82, %77, %45, %636, %34, %37, %918, %906, %510, %449, %175, %32
  %923 = phi ptr [ %33, %32 ], [ %921, %918 ], [ %176, %175 ], [ null, %906 ], [ null, %636 ], [ null, %510 ], [ null, %449 ], [ null, %37 ], [ null, %34 ], [ null, %45 ], [ null, %77 ], [ null, %82 ], [ null, %72 ], [ null, %109 ], [ null, %114 ], [ null, %177 ], [ null, %695 ], [ null, %882 ], [ null, %144 ]
  call void @llvm.lifetime.end.p0(i64 256, ptr nonnull %5) #7
  call void @llvm.lifetime.end.p0(i64 1, ptr nonnull %4) #7
  call void @llvm.lifetime.end.p0(i64 12, ptr nonnull %3) #7
  ret ptr %923
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: noreturn nounwind
declare void @__assert_fail(ptr noundef, ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #2

declare void @LogMagickEvent(i32 noundef, ptr noundef, ptr noundef, ...) local_unnamed_addr #3

declare ptr @GetMagickModule() local_unnamed_addr #3

declare ptr @AcquireImage(ptr noundef) local_unnamed_addr #3

declare i32 @OpenBlob(ptr noundef, ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #3

declare ptr @DestroyImageList(ptr noundef) local_unnamed_addr #3

declare i64 @ReadBlob(ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #3

declare signext i16 @ReadBlobLSBShort(ptr noundef) local_unnamed_addr #3

declare i32 @ReadBlobByte(ptr noundef) local_unnamed_addr #3

declare i32 @EOFBlob(ptr noundef) local_unnamed_addr #3

declare ptr @AcquireQuantumMemory(i64 noundef, i64 noundef) local_unnamed_addr #3

declare zeroext i16 @ScaleShortToQuantum(i16 noundef signext) local_unnamed_addr #3

declare i32 @SetImageProperty(ptr noundef, ptr noundef, ptr noundef) local_unnamed_addr #3

declare ptr @DestroyString(ptr noundef) local_unnamed_addr #3

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

declare i32 @SetImageExtent(ptr noundef, i64 noundef, i64 noundef) local_unnamed_addr #3

declare ptr @AcquireVirtualMemory(i64 noundef, i64 noundef) local_unnamed_addr #3

declare ptr @GetVirtualMemoryBlob(ptr noundef) local_unnamed_addr #3

declare signext i16 @ReadBlobLSBSignedShort(ptr noundef) local_unnamed_addr #3

declare ptr @RelinquishMagickMemory(ptr noundef) local_unnamed_addr #3

declare ptr @RelinquishVirtualMemory(ptr noundef) local_unnamed_addr #3

declare i32 @IsValidColormapIndex(ptr noundef, i64 noundef, ptr noundef, ptr noundef) local_unnamed_addr #3

declare ptr @QueueAuthenticPixels(ptr noundef, i64 noundef, i64 noundef, i64 noundef, i64 noundef, ptr noundef) local_unnamed_addr #3

declare void @SetPixelRed(ptr noundef, i16 noundef zeroext) local_unnamed_addr #3

declare zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext) local_unnamed_addr #3

declare void @SetPixelGreen(ptr noundef, i16 noundef zeroext) local_unnamed_addr #3

declare void @SetPixelBlue(ptr noundef, i16 noundef zeroext) local_unnamed_addr #3

declare void @SetPixelAlpha(ptr noundef, i16 noundef zeroext) local_unnamed_addr #3

declare i32 @SyncAuthenticPixels(ptr noundef, ptr noundef) local_unnamed_addr #3

declare i32 @SetImageProgress(ptr noundef, i32 noundef, i64 noundef, i64 noundef) local_unnamed_addr #3

declare i32 @AcquireImageColormap(ptr noundef, i64 noundef) local_unnamed_addr #3

declare ptr @GetAuthenticIndexQueue(ptr noundef) local_unnamed_addr #3

declare void @SetPixelIndex(ptr noundef, i8 noundef zeroext) local_unnamed_addr #3

declare i32 @SyncImage(ptr noundef) local_unnamed_addr #3

declare void @AcquireNextImage(ptr noundef, ptr noundef) local_unnamed_addr #3

declare ptr @GetNextImageInList(ptr noundef) local_unnamed_addr #3

declare ptr @SyncNextImageInList(ptr noundef) local_unnamed_addr #3

declare i64 @TellBlob(ptr noundef) local_unnamed_addr #3

declare i64 @GetBlobSize(ptr noundef) local_unnamed_addr #3

declare i32 @CloseBlob(ptr noundef) local_unnamed_addr #3

declare ptr @GetFirstImageInList(ptr noundef) local_unnamed_addr #3

; Function Attrs: nofree nounwind willreturn memory(argmem: read)
declare i32 @bcmp(ptr nocapture, ptr nocapture, i64) local_unnamed_addr #4

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i64 @llvm.umax.i64(i64, i64) #5

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: write)
declare void @llvm.memset.p0.i64(ptr nocapture writeonly, i8, i64, i1 immarg) #6

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i64 @llvm.smax.i64(i64, i64) #5

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { noreturn nounwind "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { nofree nounwind willreturn memory(argmem: read) }
attributes #5 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #6 = { nocallback nofree nounwind willreturn memory(argmem: write) }
attributes #7 = { nounwind }
attributes #8 = { noreturn nounwind }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !7, i64 0}
!6 = !{!"_ImageInfo", !7, i64 0, !7, i64 4, !10, i64 8, !7, i64 16, !7, i64 20, !7, i64 24}
!7 = !{!"int", !8, i64 0}
!8 = !{!"omnipotent char", !9, i64 0}
!9 = !{!"Simple C/C++ TBAA"}
!10 = !{!"any pointer", !8, i64 0}
!11 = !{!6, !7, i64 4}
!12 = !{!6, !10, i64 8}
!13 = !{!14, !7, i64 0}
!14 = !{!"_ExceptionInfo", !7, i64 0}
!15 = !{!16, !7, i64 24}
!16 = !{!"_Image", !7, i64 0, !17, i64 8, !17, i64 16, !18, i64 24, !7, i64 32, !7, i64 36, !10, i64 40, !17, i64 48, !7, i64 56, !10, i64 64, !10, i64 72, !10, i64 80, !10, i64 88}
!17 = !{!"long", !8, i64 0}
!18 = !{!"", !7, i64 0, !7, i64 4}
!19 = !{!16, !7, i64 28}
!20 = !{!16, !17, i64 8}
!21 = !{!16, !17, i64 16}
!22 = !{!16, !7, i64 32}
!23 = !{!8, !8, i64 0}
!24 = distinct !{!24, !25}
!25 = !{!"llvm.loop.mustprogress"}
!26 = distinct !{!26, !25}
!27 = distinct !{!27, !25}
!28 = !{!6, !7, i64 16}
!29 = !{!6, !7, i64 20}
!30 = !{!16, !7, i64 36}
!31 = !{!6, !7, i64 24}
!32 = distinct !{!32, !25, !33, !34}
!33 = !{!"llvm.loop.isvectorized", i32 1}
!34 = !{!"llvm.loop.unroll.runtime.disable"}
!35 = distinct !{!35, !36}
!36 = !{!"llvm.loop.unroll.disable"}
!37 = distinct !{!37, !25, !33, !34}
!38 = distinct !{!38, !36}
!39 = distinct !{!39, !25, !33}
!40 = distinct !{!40, !25, !33}
!41 = distinct !{!41, !25}
!42 = distinct !{!42, !25}
!43 = distinct !{!43, !25}
!44 = distinct !{!44, !25}
!45 = distinct !{!45, !25}
!46 = distinct !{!46, !25}
!47 = distinct !{!47, !25}
!48 = distinct !{!48, !25}
!49 = !{!16, !10, i64 72}
!50 = distinct !{!50, !25}
!51 = !{!16, !17, i64 48}
!52 = !{!16, !10, i64 40}
!53 = !{!54, !55, i64 0}
!54 = !{!"_PixelPacket", !55, i64 0, !55, i64 2, !55, i64 4, !55, i64 6}
!55 = !{!"short", !8, i64 0}
!56 = !{!54, !55, i64 2}
!57 = !{!54, !55, i64 4}
!58 = distinct !{!58, !25}
!59 = distinct !{!59, !25}
!60 = distinct !{!60, !25}
!61 = distinct !{!61, !25}
!62 = distinct !{!62, !25}
!63 = distinct !{!63, !25}
!64 = !{!16, !7, i64 56}
!65 = distinct !{!65, !25}
