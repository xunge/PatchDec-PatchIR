; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/before.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct._ImageInfo = type { i32, i32, ptr, i32, i32, i32 }
%struct._Image = type { i32, i64, i64, %struct.anon, i32, i32, ptr, i64, i32, ptr, ptr, ptr, ptr }
%struct.anon = type { i32, i32 }
%struct._PixelPacket = type { i16, i16, i16, i16 }

@.str = private unnamed_addr constant [39 x i8] c"image_info != (const ImageInfo *) NULL\00", align 1
@.str.1 = private unnamed_addr constant [75 x i8] c"/home/jiang/dataset/vulnerability_objects/.staging/10111-ivbs5nkm/before.c\00", align 1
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
  br label %918

34:                                               ; preds = %28
  %35 = call i64 @ReadBlob(ptr noundef %29, i64 noundef 2, ptr noundef nonnull %3) #7
  %36 = icmp eq i64 %35, 2
  br i1 %36, label %37, label %918

37:                                               ; preds = %34
  %38 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %39 = icmp eq i32 %38, 0
  br i1 %39, label %40, label %918

40:                                               ; preds = %37
  %41 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 3
  %42 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 4
  %43 = getelementptr inbounds %struct._ImageInfo, ptr %0, i64 0, i32 5
  %44 = getelementptr i8, ptr %5, i64 -1
  br label %45

45:                                               ; preds = %40, %910
  %46 = phi ptr [ %911, %910 ], [ %29, %40 ]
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
  br i1 %71, label %918, label %72

72:                                               ; preds = %45
  %73 = zext nneg i32 %70 to i64
  %74 = shl nuw nsw i64 1, %73
  %75 = and i32 %64, -3
  %76 = icmp eq i32 %75, 0
  br i1 %76, label %918, label %77

77:                                               ; preds = %72
  %78 = icmp ugt i32 %67, 254
  %79 = select i1 %61, i1 %78, i1 false
  %80 = icmp ne i32 %66, 8
  %81 = select i1 %79, i1 true, i1 %80
  br i1 %81, label %918, label %82

82:                                               ; preds = %77
  %83 = load i64, ptr %55, align 8, !tbaa !20
  %84 = icmp eq i64 %83, 0
  br i1 %84, label %918, label %85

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
  br i1 %111, label %112, label %918

112:                                              ; preds = %109
  %113 = icmp eq i32 %67, 0
  br i1 %113, label %135, label %114

114:                                              ; preds = %112
  %115 = shl nuw nsw i64 3, %73
  %116 = call ptr @AcquireQuantumMemory(i64 noundef %68, i64 noundef %115) #7
  %117 = icmp eq ptr %116, null
  br i1 %117, label %918, label %118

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
  br i1 %146, label %918, label %147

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
  br i1 %169, label %170, label %914

170:                                              ; preds = %163, %160, %157
  %171 = load i64, ptr %55, align 8, !tbaa !20
  %172 = load i64, ptr %58, align 8, !tbaa !21
  %173 = call i32 @SetImageExtent(ptr noundef %46, i64 noundef %171, i64 noundef %172) #7
  %174 = icmp eq i32 %173, 0
  br i1 %174, label %175, label %177

175:                                              ; preds = %170
  %176 = call ptr @DestroyImageList(ptr noundef nonnull %46) #7
  br label %918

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
  br i1 %190, label %918, label %191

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

386:                                              ; preds = %557, %381
  %387 = phi i64 [ %382, %381 ], [ %558, %557 ]
  %388 = phi i64 [ 0, %381 ], [ %559, %557 ]
  %389 = phi i64 [ 0, %381 ], [ %560, %557 ]
  %390 = phi i8 [ 0, %381 ], [ %561, %557 ]
  %391 = phi i32 [ %383, %381 ], [ %562, %557 ]
  %392 = and i32 %391, 63
  switch i32 %392, label %557 [
    i32 1, label %393
    i32 2, label %404
    i32 3, label %410
    i32 5, label %421
    i32 6, label %477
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
  br label %557

404:                                              ; preds = %386
  %405 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %406 = trunc i32 %405 to i8
  %407 = and i32 %405, 255
  %408 = icmp eq i32 %407, 255
  %409 = select i1 %408, i8 %385, i8 %406
  br label %557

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
  br label %557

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
  %439 = add nsw i32 %429, 1
  %440 = sext i32 %439 to i64
  %441 = mul nsw i64 %181, %440
  %442 = add i64 %438, %441
  %443 = icmp ugt i64 %442, %195
  br i1 %443, label %444, label %449

444:                                              ; preds = %428
  br i1 %113, label %447, label %445

445:                                              ; preds = %444
  %446 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %447

447:                                              ; preds = %445, %444
  %448 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %918

449:                                              ; preds = %428
  %450 = icmp sgt i32 %429, -1
  br i1 %450, label %451, label %469

451:                                              ; preds = %449
  %452 = getelementptr inbounds i8, ptr %196, i64 %438
  br label %453

453:                                              ; preds = %451, %465
  %454 = phi ptr [ %466, %465 ], [ %452, %451 ]
  %455 = phi i64 [ %467, %465 ], [ 0, %451 ]
  %456 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  %457 = trunc i32 %456 to i8
  %458 = load i64, ptr %58, align 8, !tbaa !21
  %459 = icmp slt i64 %389, %458
  br i1 %459, label %460, label %465

460:                                              ; preds = %453
  %461 = add nsw i64 %455, %388
  %462 = load i64, ptr %55, align 8, !tbaa !20
  %463 = icmp slt i64 %461, %462
  br i1 %463, label %464, label %465

464:                                              ; preds = %460
  store i8 %457, ptr %454, align 1, !tbaa !23
  br label %465

465:                                              ; preds = %464, %460, %453
  %466 = getelementptr inbounds i8, ptr %454, i64 %181
  %467 = add nuw nsw i64 %455, 1
  %468 = icmp eq i64 %467, %440
  br i1 %468, label %469, label %453, !llvm.loop !42

469:                                              ; preds = %465, %449
  %470 = phi i64 [ 0, %449 ], [ %440, %465 ]
  %471 = and i32 %429, 1
  %472 = icmp eq i32 %471, 0
  br i1 %472, label %473, label %475

473:                                              ; preds = %469
  %474 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  br label %475

475:                                              ; preds = %473, %469
  %476 = add nsw i64 %388, %440
  br label %557

477:                                              ; preds = %386
  %478 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %479 = and i32 %391, 64
  %480 = icmp eq i32 %479, 0
  br i1 %480, label %484, label %481

481:                                              ; preds = %477
  %482 = call signext i16 @ReadBlobLSBSignedShort(ptr noundef %46) #7
  %483 = sext i16 %482 to i32
  br label %484

484:                                              ; preds = %481, %477
  %485 = phi i32 [ %483, %481 ], [ %478, %477 ]
  %486 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %487 = trunc i32 %486 to i8
  %488 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %489 = add nsw i32 %485, 1
  %490 = load i64, ptr %58, align 8, !tbaa !21
  %491 = xor i64 %389, -1
  %492 = add i64 %490, %491
  %493 = load i64, ptr %55, align 8, !tbaa !20
  %494 = mul i64 %492, %493
  %495 = add i64 %494, %388
  %496 = mul i64 %495, %181
  %497 = zext i8 %390 to i64
  %498 = add i64 %496, %497
  %499 = sext i32 %489 to i64
  %500 = mul nsw i64 %181, %499
  %501 = add i64 %498, %500
  %502 = icmp ugt i64 %501, %195
  br i1 %502, label %503, label %508

503:                                              ; preds = %484
  br i1 %113, label %506, label %504

504:                                              ; preds = %503
  %505 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %506

506:                                              ; preds = %504, %503
  %507 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %918

508:                                              ; preds = %484
  %509 = icmp sgt i32 %485, -1
  br i1 %509, label %510, label %554

510:                                              ; preds = %508
  %511 = getelementptr inbounds i8, ptr %196, i64 %498
  %512 = and i64 %499, 1
  %513 = icmp eq i32 %485, 0
  br i1 %513, label %542, label %514

514:                                              ; preds = %510
  %515 = and i64 %499, 2147483646
  br label %516

516:                                              ; preds = %537, %514
  %517 = phi ptr [ %511, %514 ], [ %538, %537 ]
  %518 = phi i64 [ 0, %514 ], [ %539, %537 ]
  %519 = phi i64 [ 0, %514 ], [ %540, %537 ]
  %520 = load i64, ptr %58, align 8, !tbaa !21
  %521 = icmp slt i64 %389, %520
  br i1 %521, label %522, label %527

522:                                              ; preds = %516
  %523 = add nsw i64 %518, %388
  %524 = load i64, ptr %55, align 8, !tbaa !20
  %525 = icmp slt i64 %523, %524
  br i1 %525, label %526, label %527

526:                                              ; preds = %522
  store i8 %487, ptr %517, align 1, !tbaa !23
  br label %527

527:                                              ; preds = %526, %522, %516
  %528 = getelementptr inbounds i8, ptr %517, i64 %181
  %529 = load i64, ptr %58, align 8, !tbaa !21
  %530 = icmp slt i64 %389, %529
  br i1 %530, label %531, label %537

531:                                              ; preds = %527
  %532 = or disjoint i64 %518, 1
  %533 = add nsw i64 %532, %388
  %534 = load i64, ptr %55, align 8, !tbaa !20
  %535 = icmp slt i64 %533, %534
  br i1 %535, label %536, label %537

536:                                              ; preds = %531
  store i8 %487, ptr %528, align 1, !tbaa !23
  br label %537

537:                                              ; preds = %536, %531, %527
  %538 = getelementptr inbounds i8, ptr %528, i64 %181
  %539 = add nuw nsw i64 %518, 2
  %540 = add i64 %519, 2
  %541 = icmp eq i64 %540, %515
  br i1 %541, label %542, label %516, !llvm.loop !43

542:                                              ; preds = %537, %510
  %543 = phi ptr [ %511, %510 ], [ %538, %537 ]
  %544 = phi i64 [ 0, %510 ], [ %539, %537 ]
  %545 = icmp eq i64 %512, 0
  br i1 %545, label %554, label %546

546:                                              ; preds = %542
  %547 = load i64, ptr %58, align 8, !tbaa !21
  %548 = icmp slt i64 %389, %547
  br i1 %548, label %549, label %554

549:                                              ; preds = %546
  %550 = add nsw i64 %544, %388
  %551 = load i64, ptr %55, align 8, !tbaa !20
  %552 = icmp slt i64 %550, %551
  br i1 %552, label %553, label %554

553:                                              ; preds = %549
  store i8 %487, ptr %543, align 1, !tbaa !23
  br label %554

554:                                              ; preds = %542, %553, %549, %546, %508
  %555 = phi i64 [ 0, %508 ], [ %499, %546 ], [ %499, %549 ], [ %499, %553 ], [ %499, %542 ]
  %556 = add nsw i64 %388, %499
  br label %557

557:                                              ; preds = %386, %554, %475, %417, %404, %400
  %558 = phi i64 [ %387, %386 ], [ %555, %554 ], [ %470, %475 ], [ %387, %417 ], [ %387, %404 ], [ %387, %400 ]
  %559 = phi i64 [ %388, %386 ], [ %556, %554 ], [ %476, %475 ], [ %420, %417 ], [ 0, %404 ], [ 0, %400 ]
  %560 = phi i64 [ %389, %386 ], [ %389, %554 ], [ %389, %475 ], [ %389, %417 ], [ %389, %404 ], [ %403, %400 ]
  %561 = phi i8 [ %390, %386 ], [ %390, %554 ], [ %390, %475 ], [ %390, %417 ], [ %409, %404 ], [ %390, %400 ]
  %562 = call i32 @ReadBlobByte(ptr noundef %46) #7
  %563 = and i32 %562, 63
  %564 = icmp ne i32 %563, 7
  %565 = icmp ne i32 %562, -1
  %566 = and i1 %565, %564
  br i1 %566, label %386, label %567, !llvm.loop !44

567:                                              ; preds = %557
  br i1 %113, label %635, label %568

568:                                              ; preds = %567
  %569 = trunc i64 %74 to i32
  %570 = add i32 %569, -1
  %571 = icmp eq i32 %67, 1
  br i1 %571, label %572, label %591

572:                                              ; preds = %568
  %573 = icmp sgt i64 %184, 0
  br i1 %573, label %574, label %626

574:                                              ; preds = %572, %583
  %575 = phi ptr [ %588, %583 ], [ %196, %572 ]
  %576 = phi i64 [ %589, %583 ], [ 0, %572 ]
  %577 = load i8, ptr %575, align 1, !tbaa !23
  %578 = zext i8 %577 to i32
  %579 = and i32 %570, %578
  %580 = zext nneg i32 %579 to i64
  %581 = call i32 @IsValidColormapIndex(ptr noundef %46, i64 noundef %580, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %582 = icmp eq i32 %581, 0
  br i1 %582, label %626, label %583

583:                                              ; preds = %574
  %584 = load i8, ptr %4, align 1, !tbaa !23
  %585 = zext i8 %584 to i64
  %586 = getelementptr inbounds i8, ptr %137, i64 %585
  %587 = load i8, ptr %586, align 1, !tbaa !23
  store i8 %587, ptr %575, align 1, !tbaa !23
  %588 = getelementptr inbounds i8, ptr %575, i64 1
  %589 = add nuw nsw i64 %576, 1
  %590 = icmp eq i64 %589, %184
  br i1 %590, label %626, label %574, !llvm.loop !45

591:                                              ; preds = %568
  %592 = icmp ugt i64 %181, 2
  %593 = icmp ugt i32 %67, 2
  %594 = select i1 %592, i1 %593, i1 false
  br i1 %594, label %595, label %626

595:                                              ; preds = %591
  %596 = icmp sgt i64 %184, 0
  br i1 %596, label %597, label %626

597:                                              ; preds = %595
  %598 = icmp sgt i64 %181, 0
  br label %599

599:                                              ; preds = %597, %621
  %600 = phi ptr [ %196, %597 ], [ %622, %621 ]
  %601 = phi i64 [ 0, %597 ], [ %624, %621 ]
  br i1 %598, label %602, label %621

602:                                              ; preds = %599, %613
  %603 = phi i64 [ %619, %613 ], [ 0, %599 ]
  %604 = phi ptr [ %618, %613 ], [ %600, %599 ]
  %605 = shl i64 %603, %73
  %606 = load i8, ptr %604, align 1, !tbaa !23
  %607 = zext i8 %606 to i32
  %608 = and i32 %570, %607
  %609 = zext nneg i32 %608 to i64
  %610 = add i64 %605, %609
  %611 = call i32 @IsValidColormapIndex(ptr noundef %46, i64 noundef %610, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %612 = icmp eq i32 %611, 0
  br i1 %612, label %621, label %613

613:                                              ; preds = %602
  %614 = load i8, ptr %4, align 1, !tbaa !23
  %615 = zext i8 %614 to i64
  %616 = getelementptr inbounds i8, ptr %137, i64 %615
  %617 = load i8, ptr %616, align 1, !tbaa !23
  store i8 %617, ptr %604, align 1, !tbaa !23
  %618 = getelementptr inbounds i8, ptr %604, i64 1
  %619 = add nuw nsw i64 %603, 1
  %620 = icmp eq i64 %619, %181
  br i1 %620, label %621, label %602, !llvm.loop !46

621:                                              ; preds = %602, %613, %599
  %622 = phi ptr [ %600, %599 ], [ %618, %613 ], [ %604, %602 ]
  %623 = phi i64 [ 0, %599 ], [ %181, %613 ], [ %603, %602 ]
  %624 = add nuw nsw i64 %601, 1
  %625 = icmp eq i64 %624, %184
  br i1 %625, label %626, label %599, !llvm.loop !47

626:                                              ; preds = %621, %574, %583, %595, %572, %591
  %627 = phi i64 [ %558, %591 ], [ 0, %572 ], [ 0, %595 ], [ %576, %574 ], [ %184, %583 ], [ %184, %621 ]
  %628 = phi i64 [ %181, %591 ], [ %181, %572 ], [ %181, %595 ], [ %181, %583 ], [ %181, %574 ], [ %623, %621 ]
  %629 = icmp slt i64 %627, %184
  %630 = icmp slt i64 %628, %181
  %631 = select i1 %629, i1 true, i1 %630
  br i1 %631, label %632, label %635

632:                                              ; preds = %626
  %633 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  %634 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  br label %918

635:                                              ; preds = %626, %567
  %636 = icmp ugt i64 %181, 2
  br i1 %636, label %637, label %691

637:                                              ; preds = %635
  %638 = load i64, ptr %58, align 8, !tbaa !21
  %639 = icmp sgt i64 %638, 0
  br i1 %639, label %640, label %875

640:                                              ; preds = %637
  %641 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %642

642:                                              ; preds = %640, %687
  %643 = phi i64 [ 0, %640 ], [ %688, %687 ]
  %644 = phi ptr [ %196, %640 ], [ %677, %687 ]
  %645 = load i64, ptr %55, align 8, !tbaa !20
  %646 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %643, i64 noundef %645, i64 noundef 1, ptr noundef nonnull %1) #7
  %647 = icmp eq ptr %646, null
  br i1 %647, label %875, label %648

648:                                              ; preds = %642
  %649 = load i64, ptr %55, align 8, !tbaa !20
  %650 = icmp sgt i64 %649, 0
  br i1 %650, label %651, label %676

651:                                              ; preds = %648, %670
  %652 = phi i64 [ %673, %670 ], [ 0, %648 ]
  %653 = phi ptr [ %672, %670 ], [ %646, %648 ]
  %654 = phi ptr [ %671, %670 ], [ %644, %648 ]
  %655 = getelementptr inbounds i8, ptr %654, i64 1
  %656 = load i8, ptr %654, align 1, !tbaa !23
  %657 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %656) #7
  call void @SetPixelRed(ptr noundef nonnull %653, i16 noundef zeroext %657) #7
  %658 = getelementptr inbounds i8, ptr %654, i64 2
  %659 = load i8, ptr %655, align 1, !tbaa !23
  %660 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %659) #7
  call void @SetPixelGreen(ptr noundef nonnull %653, i16 noundef zeroext %660) #7
  %661 = getelementptr inbounds i8, ptr %654, i64 3
  %662 = load i8, ptr %658, align 1, !tbaa !23
  %663 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %662) #7
  call void @SetPixelBlue(ptr noundef nonnull %653, i16 noundef zeroext %663) #7
  %664 = load i32, ptr %63, align 8, !tbaa !22
  %665 = icmp eq i32 %664, 0
  br i1 %665, label %670, label %666

666:                                              ; preds = %651
  %667 = getelementptr inbounds i8, ptr %654, i64 4
  %668 = load i8, ptr %661, align 1, !tbaa !23
  %669 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %668) #7
  call void @SetPixelAlpha(ptr noundef nonnull %653, i16 noundef zeroext %669) #7
  br label %670

670:                                              ; preds = %666, %651
  %671 = phi ptr [ %667, %666 ], [ %661, %651 ]
  %672 = getelementptr inbounds %struct._PixelPacket, ptr %653, i64 1
  %673 = add nuw nsw i64 %652, 1
  %674 = load i64, ptr %55, align 8, !tbaa !20
  %675 = icmp slt i64 %673, %674
  br i1 %675, label %651, label %676, !llvm.loop !48

676:                                              ; preds = %670, %648
  %677 = phi ptr [ %644, %648 ], [ %671, %670 ]
  %678 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %679 = icmp eq i32 %678, 0
  br i1 %679, label %875, label %680

680:                                              ; preds = %676
  %681 = load ptr, ptr %641, align 8, !tbaa !49
  %682 = icmp eq ptr %681, null
  br i1 %682, label %683, label %687

683:                                              ; preds = %680
  %684 = load i64, ptr %58, align 8, !tbaa !21
  %685 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %643, i64 noundef %684) #7
  %686 = icmp eq i32 %685, 0
  br i1 %686, label %875, label %687

687:                                              ; preds = %680, %683
  %688 = add nuw nsw i64 %643, 1
  %689 = load i64, ptr %58, align 8, !tbaa !21
  %690 = icmp slt i64 %688, %689
  br i1 %690, label %642, label %875, !llvm.loop !50

691:                                              ; preds = %635
  %692 = select i1 %113, i64 256, i64 %74
  %693 = call i32 @AcquireImageColormap(ptr noundef %46, i64 noundef %692) #7
  %694 = icmp eq i32 %693, 0
  br i1 %694, label %918, label %695

695:                                              ; preds = %691
  switch i32 %67, label %702 [
    i32 1, label %696
    i32 0, label %745
  ]

696:                                              ; preds = %695
  %697 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  %698 = load i64, ptr %697, align 8, !tbaa !51
  %699 = icmp sgt i64 %698, 0
  br i1 %699, label %700, label %745

700:                                              ; preds = %696
  %701 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  br label %709

702:                                              ; preds = %695
  %703 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  %704 = load i64, ptr %703, align 8, !tbaa !51
  %705 = icmp sgt i64 %704, 0
  br i1 %705, label %706, label %745

706:                                              ; preds = %702
  %707 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %708 = shl nuw nsw i64 2, %73
  br label %724

709:                                              ; preds = %700, %709
  %710 = phi i64 [ 0, %700 ], [ %721, %709 ]
  %711 = trunc i64 %710 to i8
  %712 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %711) #7
  %713 = load ptr, ptr %701, align 8, !tbaa !52
  %714 = getelementptr inbounds %struct._PixelPacket, ptr %713, i64 %710
  store i16 %712, ptr %714, align 2, !tbaa !53
  %715 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %711) #7
  %716 = load ptr, ptr %701, align 8, !tbaa !52
  %717 = getelementptr inbounds %struct._PixelPacket, ptr %716, i64 %710, i32 1
  store i16 %715, ptr %717, align 2, !tbaa !56
  %718 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %711) #7
  %719 = load ptr, ptr %701, align 8, !tbaa !52
  %720 = getelementptr inbounds %struct._PixelPacket, ptr %719, i64 %710, i32 2
  store i16 %718, ptr %720, align 2, !tbaa !57
  %721 = add nuw nsw i64 %710, 1
  %722 = load i64, ptr %697, align 8, !tbaa !51
  %723 = icmp slt i64 %721, %722
  br i1 %723, label %709, label %745, !llvm.loop !58

724:                                              ; preds = %706, %724
  %725 = phi ptr [ %137, %706 ], [ %741, %724 ]
  %726 = phi i64 [ 0, %706 ], [ %742, %724 ]
  %727 = load i8, ptr %725, align 1, !tbaa !23
  %728 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %727) #7
  %729 = load ptr, ptr %707, align 8, !tbaa !52
  %730 = getelementptr inbounds %struct._PixelPacket, ptr %729, i64 %726
  store i16 %728, ptr %730, align 2, !tbaa !53
  %731 = getelementptr inbounds i8, ptr %725, i64 %692
  %732 = load i8, ptr %731, align 1, !tbaa !23
  %733 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %732) #7
  %734 = load ptr, ptr %707, align 8, !tbaa !52
  %735 = getelementptr inbounds %struct._PixelPacket, ptr %734, i64 %726, i32 1
  store i16 %733, ptr %735, align 2, !tbaa !56
  %736 = getelementptr inbounds i8, ptr %725, i64 %708
  %737 = load i8, ptr %736, align 1, !tbaa !23
  %738 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %737) #7
  %739 = load ptr, ptr %707, align 8, !tbaa !52
  %740 = getelementptr inbounds %struct._PixelPacket, ptr %739, i64 %726, i32 2
  store i16 %738, ptr %740, align 2, !tbaa !57
  %741 = getelementptr inbounds i8, ptr %725, i64 1
  %742 = add nuw nsw i64 %726, 1
  %743 = load i64, ptr %703, align 8, !tbaa !51
  %744 = icmp slt i64 %742, %743
  br i1 %744, label %724, label %745, !llvm.loop !59

745:                                              ; preds = %709, %724, %696, %702, %695
  %746 = load i32, ptr %63, align 8, !tbaa !22
  %747 = icmp eq i32 %746, 0
  %748 = load i64, ptr %58, align 8, !tbaa !21
  %749 = icmp sgt i64 %748, 0
  br i1 %747, label %754, label %750

750:                                              ; preds = %745
  br i1 %749, label %751, label %869

751:                                              ; preds = %750
  %752 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %753 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %793

754:                                              ; preds = %745
  br i1 %749, label %755, label %791

755:                                              ; preds = %754
  %756 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 10
  br label %757

757:                                              ; preds = %755, %787
  %758 = phi i64 [ 0, %755 ], [ %788, %787 ]
  %759 = phi ptr [ %196, %755 ], [ %777, %787 ]
  %760 = load i64, ptr %55, align 8, !tbaa !20
  %761 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %758, i64 noundef %760, i64 noundef 1, ptr noundef nonnull %1) #7
  %762 = icmp eq ptr %761, null
  br i1 %762, label %791, label %763

763:                                              ; preds = %757
  %764 = call ptr @GetAuthenticIndexQueue(ptr noundef nonnull %46) #7
  %765 = load i64, ptr %55, align 8, !tbaa !20
  %766 = icmp sgt i64 %765, 0
  br i1 %766, label %767, label %776

767:                                              ; preds = %763, %767
  %768 = phi i64 [ %773, %767 ], [ 0, %763 ]
  %769 = phi ptr [ %771, %767 ], [ %759, %763 ]
  %770 = getelementptr inbounds i8, ptr %764, i64 %768
  %771 = getelementptr inbounds i8, ptr %769, i64 1
  %772 = load i8, ptr %769, align 1, !tbaa !23
  call void @SetPixelIndex(ptr noundef %770, i8 noundef zeroext %772) #7
  %773 = add nuw nsw i64 %768, 1
  %774 = load i64, ptr %55, align 8, !tbaa !20
  %775 = icmp slt i64 %773, %774
  br i1 %775, label %767, label %776, !llvm.loop !60

776:                                              ; preds = %767, %763
  %777 = phi ptr [ %759, %763 ], [ %771, %767 ]
  %778 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %779 = icmp eq i32 %778, 0
  br i1 %779, label %791, label %780

780:                                              ; preds = %776
  %781 = load ptr, ptr %756, align 8, !tbaa !49
  %782 = icmp eq ptr %781, null
  br i1 %782, label %783, label %787

783:                                              ; preds = %780
  %784 = load i64, ptr %58, align 8, !tbaa !21
  %785 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %758, i64 noundef %784) #7
  %786 = icmp eq i32 %785, 0
  br i1 %786, label %791, label %787

787:                                              ; preds = %780, %783
  %788 = add nuw nsw i64 %758, 1
  %789 = load i64, ptr %58, align 8, !tbaa !21
  %790 = icmp slt i64 %788, %789
  br i1 %790, label %757, label %791, !llvm.loop !61

791:                                              ; preds = %787, %757, %776, %783, %754
  %792 = call i32 @SyncImage(ptr noundef nonnull %46) #7
  br label %875

793:                                              ; preds = %751, %865
  %794 = phi i64 [ 0, %751 ], [ %866, %865 ]
  %795 = phi ptr [ %196, %751 ], [ %853, %865 ]
  %796 = load i64, ptr %55, align 8, !tbaa !20
  %797 = call ptr @QueueAuthenticPixels(ptr noundef nonnull %46, i64 noundef 0, i64 noundef %794, i64 noundef %796, i64 noundef 1, ptr noundef nonnull %1) #7
  %798 = icmp eq ptr %797, null
  br i1 %798, label %869, label %799

799:                                              ; preds = %793
  %800 = load i64, ptr %55, align 8, !tbaa !20
  %801 = icmp sgt i64 %800, 0
  br i1 %801, label %802, label %850

802:                                              ; preds = %799, %833
  %803 = phi i64 [ %843, %833 ], [ 0, %799 ]
  %804 = phi ptr [ %842, %833 ], [ %797, %799 ]
  %805 = phi ptr [ %839, %833 ], [ %795, %799 ]
  %806 = getelementptr inbounds i8, ptr %805, i64 1
  %807 = load i8, ptr %805, align 1, !tbaa !23
  %808 = zext i8 %807 to i64
  %809 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %808, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %810 = icmp eq i32 %809, 0
  br i1 %810, label %846, label %811

811:                                              ; preds = %802
  %812 = load ptr, ptr %752, align 8, !tbaa !52
  %813 = load i8, ptr %4, align 1, !tbaa !23
  %814 = zext i8 %813 to i64
  %815 = getelementptr inbounds %struct._PixelPacket, ptr %812, i64 %814
  %816 = load i16, ptr %815, align 2, !tbaa !53
  call void @SetPixelRed(ptr noundef nonnull %804, i16 noundef zeroext %816) #7
  %817 = getelementptr inbounds i8, ptr %805, i64 2
  %818 = load i8, ptr %806, align 1, !tbaa !23
  %819 = zext i8 %818 to i64
  %820 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %819, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %821 = icmp eq i32 %820, 0
  br i1 %821, label %846, label %822

822:                                              ; preds = %811
  %823 = load ptr, ptr %752, align 8, !tbaa !52
  %824 = load i8, ptr %4, align 1, !tbaa !23
  %825 = zext i8 %824 to i64
  %826 = getelementptr inbounds %struct._PixelPacket, ptr %823, i64 %825, i32 1
  %827 = load i16, ptr %826, align 2, !tbaa !56
  call void @SetPixelGreen(ptr noundef nonnull %804, i16 noundef zeroext %827) #7
  %828 = getelementptr inbounds i8, ptr %805, i64 3
  %829 = load i8, ptr %817, align 1, !tbaa !23
  %830 = zext i8 %829 to i64
  %831 = call i32 @IsValidColormapIndex(ptr noundef nonnull %46, i64 noundef %830, ptr noundef nonnull %4, ptr noundef nonnull %1) #7
  %832 = icmp eq i32 %831, 0
  br i1 %832, label %846, label %833

833:                                              ; preds = %822
  %834 = load ptr, ptr %752, align 8, !tbaa !52
  %835 = load i8, ptr %4, align 1, !tbaa !23
  %836 = zext i8 %835 to i64
  %837 = getelementptr inbounds %struct._PixelPacket, ptr %834, i64 %836, i32 2
  %838 = load i16, ptr %837, align 2, !tbaa !57
  call void @SetPixelBlue(ptr noundef nonnull %804, i16 noundef zeroext %838) #7
  %839 = getelementptr inbounds i8, ptr %805, i64 4
  %840 = load i8, ptr %828, align 1, !tbaa !23
  %841 = call zeroext i16 @ScaleCharToQuantum(i8 noundef zeroext %840) #7
  call void @SetPixelAlpha(ptr noundef nonnull %804, i16 noundef zeroext %841) #7
  %842 = getelementptr inbounds %struct._PixelPacket, ptr %804, i64 1
  %843 = add nuw nsw i64 %803, 1
  %844 = load i64, ptr %55, align 8, !tbaa !20
  %845 = icmp slt i64 %843, %844
  br i1 %845, label %802, label %846, !llvm.loop !62

846:                                              ; preds = %822, %811, %802, %833
  %847 = phi i64 [ %843, %833 ], [ %803, %802 ], [ %803, %811 ], [ %803, %822 ]
  %848 = phi ptr [ %839, %833 ], [ %806, %802 ], [ %817, %811 ], [ %828, %822 ]
  %849 = load i64, ptr %55, align 8, !tbaa !20
  br label %850

850:                                              ; preds = %846, %799
  %851 = phi i64 [ %800, %799 ], [ %849, %846 ]
  %852 = phi i64 [ 0, %799 ], [ %847, %846 ]
  %853 = phi ptr [ %795, %799 ], [ %848, %846 ]
  %854 = icmp slt i64 %852, %851
  br i1 %854, label %869, label %855

855:                                              ; preds = %850
  %856 = call i32 @SyncAuthenticPixels(ptr noundef nonnull %46, ptr noundef nonnull %1) #7
  %857 = icmp eq i32 %856, 0
  br i1 %857, label %869, label %858

858:                                              ; preds = %855
  %859 = load ptr, ptr %753, align 8, !tbaa !49
  %860 = icmp eq ptr %859, null
  br i1 %860, label %861, label %865

861:                                              ; preds = %858
  %862 = load i64, ptr %58, align 8, !tbaa !21
  %863 = call i32 @SetImageProgress(ptr noundef nonnull %46, i32 noundef 1, i64 noundef %794, i64 noundef %862) #7
  %864 = icmp eq i32 %863, 0
  br i1 %864, label %869, label %865

865:                                              ; preds = %858, %861
  %866 = add nuw nsw i64 %794, 1
  %867 = load i64, ptr %58, align 8, !tbaa !21
  %868 = icmp slt i64 %866, %867
  br i1 %868, label %793, label %869, !llvm.loop !63

869:                                              ; preds = %865, %793, %850, %855, %861, %750
  %870 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 6
  %871 = load ptr, ptr %870, align 8, !tbaa !52
  %872 = call ptr @RelinquishMagickMemory(ptr noundef %871) #7
  store ptr %872, ptr %870, align 8, !tbaa !52
  %873 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 8
  store i32 1, ptr %873, align 8, !tbaa !64
  %874 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 7
  store i64 0, ptr %874, align 8, !tbaa !51
  br label %875

875:                                              ; preds = %683, %676, %642, %687, %637, %791, %869
  br i1 %113, label %878, label %876

876:                                              ; preds = %875
  %877 = call ptr @RelinquishMagickMemory(ptr noundef %137) #7
  br label %878

878:                                              ; preds = %876, %875
  %879 = call ptr @RelinquishVirtualMemory(ptr noundef nonnull %189) #7
  %880 = call i32 @EOFBlob(ptr noundef nonnull %46) #7
  %881 = icmp eq i32 %880, 0
  br i1 %881, label %882, label %918

882:                                              ; preds = %878
  %883 = load i32, ptr %42, align 4, !tbaa !29
  %884 = icmp eq i32 %883, 0
  br i1 %884, label %892, label %885

885:                                              ; preds = %882
  %886 = getelementptr inbounds %struct._Image, ptr %46, i64 0, i32 5
  %887 = load i32, ptr %886, align 4, !tbaa !30
  %888 = load i32, ptr %43, align 8, !tbaa !31
  %889 = add i32 %883, -1
  %890 = add i32 %889, %888
  %891 = icmp ult i32 %887, %890
  br i1 %891, label %892, label %914

892:                                              ; preds = %885, %882
  %893 = call i32 @ReadBlobByte(ptr noundef nonnull %46) #7
  %894 = call i64 @ReadBlob(ptr noundef nonnull %46, i64 noundef 2, ptr noundef nonnull %3) #7
  %895 = icmp eq i64 %894, 0
  br i1 %895, label %914, label %896

896:                                              ; preds = %892
  %897 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %898 = icmp eq i32 %897, 0
  br i1 %898, label %899, label %910

899:                                              ; preds = %896
  call void @AcquireNextImage(ptr noundef nonnull %0, ptr noundef nonnull %46) #7
  %900 = call ptr @GetNextImageInList(ptr noundef nonnull %46) #7
  %901 = icmp eq ptr %900, null
  br i1 %901, label %902, label %904

902:                                              ; preds = %899
  %903 = call ptr @DestroyImageList(ptr noundef nonnull %46) #7
  br label %918

904:                                              ; preds = %899
  %905 = call ptr @SyncNextImageInList(ptr noundef nonnull %46) #7
  %906 = call i64 @TellBlob(ptr noundef %905) #7
  %907 = call i64 @GetBlobSize(ptr noundef %905) #7
  %908 = call i32 @SetImageProgress(ptr noundef %905, i32 noundef 2, i64 noundef %906, i64 noundef %907) #7
  %909 = icmp eq i32 %908, 0
  br i1 %909, label %914, label %910

910:                                              ; preds = %896, %904
  %911 = phi ptr [ %905, %904 ], [ %46, %896 ]
  %912 = call i32 @bcmp(ptr noundef nonnull dereferenceable(2) %3, ptr noundef nonnull dereferenceable(2) @.str.6, i64 2)
  %913 = icmp eq i32 %912, 0
  br i1 %913, label %45, label %914, !llvm.loop !65

914:                                              ; preds = %892, %904, %885, %163, %910
  %915 = phi ptr [ %46, %163 ], [ %46, %885 ], [ %911, %910 ], [ %905, %904 ], [ %46, %892 ]
  %916 = call i32 @CloseBlob(ptr noundef %915) #7
  %917 = call ptr @GetFirstImageInList(ptr noundef %915) #7
  br label %918

918:                                              ; preds = %144, %878, %691, %177, %114, %109, %72, %82, %77, %45, %632, %34, %37, %914, %902, %506, %447, %175, %32
  %919 = phi ptr [ %33, %32 ], [ %917, %914 ], [ %176, %175 ], [ null, %902 ], [ null, %632 ], [ null, %506 ], [ null, %447 ], [ null, %37 ], [ null, %34 ], [ null, %45 ], [ null, %77 ], [ null, %82 ], [ null, %72 ], [ null, %109 ], [ null, %114 ], [ null, %177 ], [ null, %691 ], [ null, %878 ], [ null, %144 ]
  call void @llvm.lifetime.end.p0(i64 256, ptr nonnull %5) #7
  call void @llvm.lifetime.end.p0(i64 1, ptr nonnull %4) #7
  call void @llvm.lifetime.end.p0(i64 12, ptr nonnull %3) #7
  ret ptr %919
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
