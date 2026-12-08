; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10100-fd7vl4v_/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10100-fd7vl4v_/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.asection = type { i32, i32, i32, i64 }

@_bfd_error_handler = external local_unnamed_addr global ptr, align 8
@.str = private unnamed_addr constant [62 x i8] c"%B:%u: bad checksum in Intel Hex file (expected %u, found %u)\00", align 1
@.str.1 = private unnamed_addr constant [7 x i8] c".sec%d\00", align 1
@.str.2 = private unnamed_addr constant [60 x i8] c"%B:%u: bad extended address record length in Intel Hex file\00", align 1
@.str.3 = private unnamed_addr constant [59 x i8] c"%B:%u: bad extended start address length in Intel Hex file\00", align 1
@.str.4 = private unnamed_addr constant [67 x i8] c"%B:%u: bad extended linear address record length in Intel Hex file\00", align 1
@.str.5 = private unnamed_addr constant [66 x i8] c"%B:%u: bad extended linear start address length in Intel Hex file\00", align 1
@.str.6 = private unnamed_addr constant [51 x i8] c"%B:%u: unrecognized ihex type %u in Intel Hex file\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @ihex_scan], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal noundef i32 @ihex_scan(ptr noundef %0) #0 {
  %2 = alloca i32, align 4
  %3 = alloca [8 x i8], align 1
  %4 = alloca [20 x i8], align 16
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %2) #7
  %5 = tail call i32 @bfd_seek(ptr noundef %0, i64 noundef 0, i32 noundef 0) #7
  %6 = icmp eq i32 %5, 0
  br i1 %6, label %7, label %386

7:                                                ; preds = %1
  store i32 0, ptr %0, align 4, !tbaa !5
  store i32 0, ptr %2, align 4, !tbaa !10
  %8 = getelementptr inbounds [8 x i8], ptr %3, i64 0, i64 1
  %9 = getelementptr inbounds i8, ptr %3, i64 2
  %10 = getelementptr inbounds i8, ptr %3, i64 3
  %11 = getelementptr inbounds i8, ptr %3, i64 4
  %12 = getelementptr inbounds i8, ptr %3, i64 5
  %13 = getelementptr inbounds i8, ptr %3, i64 6
  %14 = getelementptr inbounds i8, ptr %3, i64 7
  br label %15

15:                                               ; preds = %374, %7
  %16 = phi i64 [ %375, %374 ], [ 0, %7 ]
  %17 = phi ptr [ %376, %374 ], [ null, %7 ]
  %18 = phi i32 [ %23, %374 ], [ 1, %7 ]
  %19 = phi ptr [ %377, %374 ], [ null, %7 ]
  %20 = phi i32 [ %378, %374 ], [ 0, %7 ]
  %21 = phi i32 [ %379, %374 ], [ 0, %7 ]
  br label %22

22:                                               ; preds = %15, %26
  %23 = phi i32 [ %18, %15 ], [ %27, %26 ]
  br label %24

24:                                               ; preds = %22, %24
  %25 = call i32 @ihex_get_byte(ptr noundef nonnull %0, ptr noundef nonnull %2) #7
  switch i32 %25, label %28 [
    i32 -1, label %381
    i32 13, label %24
    i32 10, label %26
    i32 58, label %30
  ]

26:                                               ; preds = %24
  %27 = add i32 %23, 1
  br label %22, !llvm.loop !11

28:                                               ; preds = %24
  %29 = load i32, ptr %2, align 4, !tbaa !10
  call void @ihex_bad_byte(ptr noundef nonnull %0, i32 noundef %23, i32 noundef %25, i32 noundef %29) #7
  br label %386

30:                                               ; preds = %24
  call void @llvm.lifetime.start.p0(i64 8, ptr nonnull %3) #7
  %31 = call i64 @bfd_tell(ptr noundef nonnull %0) #7
  %32 = add nsw i64 %31, -1
  %33 = call i32 @bfd_bread(ptr noundef nonnull %3, i32 noundef 8, ptr noundef nonnull %0) #7
  %34 = icmp eq i32 %33, 8
  br i1 %34, label %35, label %374

35:                                               ; preds = %30, %46
  %36 = phi i64 [ %47, %46 ], [ 0, %30 ]
  %37 = getelementptr inbounds [8 x i8], ptr %3, i64 0, i64 %36
  %38 = load i8, ptr %37, align 1, !tbaa !14
  %39 = freeze i8 %38
  %40 = add i8 %39, -48
  %41 = icmp ult i8 %40, 10
  br i1 %41, label %46, label %42

42:                                               ; preds = %35
  switch i8 %39, label %43 [
    i8 102, label %46
    i8 101, label %46
    i8 100, label %46
    i8 99, label %46
    i8 98, label %46
    i8 97, label %46
    i8 70, label %46
    i8 69, label %46
    i8 68, label %46
    i8 67, label %46
    i8 66, label %46
    i8 65, label %46
  ]

43:                                               ; preds = %42
  %44 = zext i8 %39 to i32
  %45 = load i32, ptr %2, align 4, !tbaa !10
  call void @ihex_bad_byte(ptr noundef nonnull %0, i32 noundef %23, i32 noundef %44, i32 noundef %45) #7
  br label %374

46:                                               ; preds = %42, %42, %42, %42, %42, %42, %42, %42, %42, %42, %42, %42, %35
  %47 = add nuw nsw i64 %36, 1
  %48 = icmp eq i64 %47, 8
  br i1 %48, label %49, label %35, !llvm.loop !15

49:                                               ; preds = %46
  %50 = load i8, ptr %3, align 1, !tbaa !14
  %51 = zext i8 %50 to i32
  %52 = shl nuw nsw i32 %51, 4
  %53 = load i8, ptr %8, align 1, !tbaa !14
  %54 = zext i8 %53 to i32
  %55 = add nuw nsw i32 %52, %54
  %56 = add nsw i32 %55, -816
  %57 = load i8, ptr %9, align 1, !tbaa !14
  %58 = zext i8 %57 to i32
  %59 = shl nuw nsw i32 %58, 12
  %60 = load i8, ptr %10, align 1, !tbaa !14
  %61 = zext i8 %60 to i32
  %62 = shl nuw nsw i32 %61, 8
  %63 = load i8, ptr %11, align 1, !tbaa !14
  %64 = zext i8 %63 to i32
  %65 = shl nuw nsw i32 %64, 4
  %66 = load i8, ptr %12, align 1, !tbaa !14
  %67 = zext i8 %66 to i32
  %68 = add nsw i32 %59, -209712
  %69 = add nsw i32 %68, %62
  %70 = add nsw i32 %69, %65
  %71 = add nsw i32 %70, %67
  %72 = load i8, ptr %13, align 1, !tbaa !14
  %73 = zext i8 %72 to i32
  %74 = shl nuw nsw i32 %73, 4
  %75 = load i8, ptr %14, align 1, !tbaa !14
  %76 = zext i8 %75 to i32
  %77 = add nuw nsw i32 %74, %76
  %78 = add nsw i32 %77, -816
  %79 = shl nsw i32 %56, 1
  %80 = add nsw i32 %79, 2
  %81 = zext i32 %80 to i64
  %82 = icmp ugt i64 %16, %81
  br i1 %82, label %86, label %83

83:                                               ; preds = %49
  %84 = call ptr @bfd_realloc(ptr noundef %17, i32 noundef %80) #7
  %85 = icmp eq ptr %84, null
  br i1 %85, label %374, label %86

86:                                               ; preds = %83, %49
  %87 = phi i64 [ %16, %49 ], [ %81, %83 ]
  %88 = phi ptr [ %17, %49 ], [ %84, %83 ]
  %89 = call i32 @bfd_bread(ptr noundef %88, i32 noundef %80, ptr noundef nonnull %0) #7
  %90 = icmp eq i32 %89, %80
  br i1 %90, label %91, label %374

91:                                               ; preds = %86
  %92 = icmp eq i32 %80, 0
  br i1 %92, label %109, label %93

93:                                               ; preds = %91
  %94 = zext i32 %80 to i64
  br label %95

95:                                               ; preds = %93, %106
  %96 = phi i64 [ 0, %93 ], [ %107, %106 ]
  %97 = getelementptr inbounds i8, ptr %88, i64 %96
  %98 = load i8, ptr %97, align 1, !tbaa !14
  %99 = freeze i8 %98
  %100 = add i8 %99, -48
  %101 = icmp ult i8 %100, 10
  br i1 %101, label %106, label %102

102:                                              ; preds = %95
  switch i8 %99, label %103 [
    i8 102, label %106
    i8 101, label %106
    i8 100, label %106
    i8 99, label %106
    i8 98, label %106
    i8 97, label %106
    i8 70, label %106
    i8 69, label %106
    i8 68, label %106
    i8 67, label %106
    i8 66, label %106
    i8 65, label %106
  ]

103:                                              ; preds = %102
  %104 = zext i8 %99 to i32
  %105 = load i32, ptr %2, align 4, !tbaa !10
  call void @ihex_bad_byte(ptr noundef nonnull %0, i32 noundef %23, i32 noundef %104, i32 noundef %105) #7
  br label %374

106:                                              ; preds = %102, %102, %102, %102, %102, %102, %102, %102, %102, %102, %102, %102, %95
  %107 = add nuw nsw i64 %96, 1
  %108 = icmp eq i64 %107, %94
  br i1 %108, label %109, label %95, !llvm.loop !16

109:                                              ; preds = %106, %91
  %110 = add nsw i32 %71, %56
  %111 = lshr i32 %71, 8
  %112 = add nsw i32 %110, %111
  %113 = add nsw i32 %112, %78
  %114 = icmp eq i32 %56, 0
  br i1 %114, label %138, label %115

115:                                              ; preds = %109
  %116 = add nsw i32 %52, -817
  %117 = add nsw i32 %116, %54
  %118 = zext i32 %56 to i64
  br label %119

119:                                              ; preds = %115, %119
  %120 = phi i64 [ 0, %115 ], [ %134, %119 ]
  %121 = phi i32 [ %113, %115 ], [ %133, %119 ]
  %122 = shl nuw i64 %120, 1
  %123 = and i64 %122, 4294967294
  %124 = getelementptr inbounds i8, ptr %88, i64 %123
  %125 = load i8, ptr %124, align 1, !tbaa !14
  %126 = zext i8 %125 to i32
  %127 = shl nuw nsw i32 %126, 4
  %128 = getelementptr inbounds i8, ptr %124, i64 1
  %129 = load i8, ptr %128, align 1, !tbaa !14
  %130 = zext i8 %129 to i32
  %131 = add i32 %121, -816
  %132 = add i32 %131, %130
  %133 = add i32 %132, %127
  %134 = add nuw nsw i64 %120, 1
  %135 = icmp eq i64 %134, %118
  br i1 %135, label %136, label %119, !llvm.loop !17

136:                                              ; preds = %119
  %137 = add nsw i32 %117, 1
  br label %138

138:                                              ; preds = %136, %109
  %139 = phi i32 [ 0, %109 ], [ %137, %136 ]
  %140 = phi i32 [ %113, %109 ], [ %133, %136 ]
  %141 = sub i32 0, %140
  %142 = and i32 %141, 255
  %143 = shl nsw i32 %139, 1
  %144 = zext i32 %143 to i64
  %145 = getelementptr inbounds i8, ptr %88, i64 %144
  %146 = load i8, ptr %145, align 1, !tbaa !14
  %147 = zext i8 %146 to i32
  %148 = shl nuw nsw i32 %147, 4
  %149 = getelementptr inbounds i8, ptr %145, i64 1
  %150 = load i8, ptr %149, align 1, !tbaa !14
  %151 = zext i8 %150 to i32
  %152 = add nuw nsw i32 %151, -816
  %153 = add nsw i32 %152, %148
  %154 = icmp eq i32 %142, %153
  br i1 %154, label %165, label %155

155:                                              ; preds = %138
  %156 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %157 = call ptr @_(ptr noundef nonnull @.str) #7
  %158 = load i8, ptr %145, align 1, !tbaa !14
  %159 = zext i8 %158 to i32
  %160 = shl nuw nsw i32 %159, 4
  %161 = load i8, ptr %149, align 1, !tbaa !14
  %162 = zext i8 %161 to i32
  %163 = add nuw nsw i32 %162, -816
  %164 = add nsw i32 %163, %160
  call void (ptr, ...) %156(ptr noundef %157, ptr noundef nonnull %0, i32 noundef %23, i32 noundef %142, i32 noundef %164) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

165:                                              ; preds = %138
  switch i32 %77, label %371 [
    i32 816, label %166
    i32 817, label %202
    i32 818, label %209
    i32 819, label %234
    i32 820, label %279
    i32 821, label %304
  ]

166:                                              ; preds = %165
  %167 = icmp eq ptr %19, null
  br i1 %167, label %178, label %168

168:                                              ; preds = %166
  %169 = load i32, ptr %19, align 8, !tbaa !20
  %170 = getelementptr inbounds %struct.asection, ptr %19, i64 0, i32 2
  %171 = load i32, ptr %170, align 8, !tbaa !23
  %172 = add i32 %171, %169
  %173 = add i32 %21, %20
  %174 = add i32 %173, %71
  %175 = icmp eq i32 %172, %174
  br i1 %175, label %176, label %178

176:                                              ; preds = %168
  %177 = add i32 %171, %56
  store i32 %177, ptr %170, align 8, !tbaa !23
  br label %374

178:                                              ; preds = %168, %166
  %179 = icmp eq i32 %56, 0
  br i1 %179, label %374, label %180

180:                                              ; preds = %178
  call void @llvm.lifetime.start.p0(i64 20, ptr nonnull %4) #7
  %181 = call i32 @bfd_count_sections(ptr noundef nonnull %0) #7
  %182 = add i32 %181, 1
  %183 = call i32 (ptr, ptr, ...) @sprintf(ptr noundef nonnull dereferenceable(1) %4, ptr noundef nonnull dereferenceable(1) @.str.1, i32 noundef %182) #7
  %184 = call i64 @strlen(ptr noundef nonnull dereferenceable(1) %4) #8
  %185 = trunc i64 %184 to i32
  %186 = add i32 %185, 1
  %187 = call ptr @bfd_alloc(ptr noundef nonnull %0, i32 noundef %186) #7
  %188 = icmp eq ptr %187, null
  br i1 %188, label %199, label %189

189:                                              ; preds = %180
  %190 = call ptr @strcpy(ptr noundef nonnull dereferenceable(1) %187, ptr noundef nonnull dereferenceable(1) %4) #7
  %191 = call ptr @bfd_make_section_with_flags(ptr noundef nonnull %0, ptr noundef nonnull %187, i32 noundef 7) #7
  %192 = icmp eq ptr %191, null
  br i1 %192, label %199, label %193

193:                                              ; preds = %189
  %194 = add i32 %21, %20
  %195 = add i32 %194, %71
  store i32 %195, ptr %191, align 8, !tbaa !20
  %196 = getelementptr inbounds %struct.asection, ptr %191, i64 0, i32 1
  store i32 %195, ptr %196, align 4, !tbaa !24
  %197 = getelementptr inbounds %struct.asection, ptr %191, i64 0, i32 2
  store i32 %56, ptr %197, align 8, !tbaa !23
  %198 = getelementptr inbounds %struct.asection, ptr %191, i64 0, i32 3
  store i64 %32, ptr %198, align 8, !tbaa !25
  br label %199

199:                                              ; preds = %189, %180, %193
  %200 = phi ptr [ %191, %193 ], [ %19, %180 ], [ null, %189 ]
  %201 = phi i32 [ 0, %193 ], [ 2, %180 ], [ 2, %189 ]
  call void @llvm.lifetime.end.p0(i64 20, ptr nonnull %4) #7
  br label %374

202:                                              ; preds = %165
  %203 = load i32, ptr %0, align 4, !tbaa !5
  %204 = icmp eq i32 %203, 0
  br i1 %204, label %205, label %206

205:                                              ; preds = %202
  store i32 %71, ptr %0, align 4, !tbaa !5
  br label %206

206:                                              ; preds = %205, %202
  %207 = icmp eq ptr %88, null
  br i1 %207, label %374, label %208

208:                                              ; preds = %206
  call void @free(ptr noundef %88) #7
  br label %374

209:                                              ; preds = %165
  %210 = icmp eq i32 %56, 2
  br i1 %210, label %214, label %211

211:                                              ; preds = %209
  %212 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %213 = call ptr @_(ptr noundef nonnull @.str.2) #7
  call void (ptr, ...) %212(ptr noundef %213, ptr noundef nonnull %0, i32 noundef %23) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

214:                                              ; preds = %209
  %215 = load i8, ptr %88, align 1, !tbaa !14
  %216 = zext i8 %215 to i32
  %217 = shl nuw nsw i32 %216, 12
  %218 = getelementptr inbounds i8, ptr %88, i64 1
  %219 = load i8, ptr %218, align 1, !tbaa !14
  %220 = zext i8 %219 to i32
  %221 = shl nuw nsw i32 %220, 8
  %222 = add nuw nsw i32 %221, %217
  %223 = getelementptr inbounds i8, ptr %88, i64 2
  %224 = load i8, ptr %223, align 1, !tbaa !14
  %225 = zext i8 %224 to i32
  %226 = shl nuw nsw i32 %225, 4
  %227 = add nuw nsw i32 %222, %226
  %228 = getelementptr inbounds i8, ptr %88, i64 3
  %229 = load i8, ptr %228, align 1, !tbaa !14
  %230 = zext i8 %229 to i32
  %231 = add nuw nsw i32 %227, %230
  %232 = shl nuw nsw i32 %231, 4
  %233 = add nsw i32 %232, -3355392
  br label %374

234:                                              ; preds = %165
  %235 = icmp eq i32 %56, 4
  br i1 %235, label %239, label %236

236:                                              ; preds = %234
  %237 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %238 = call ptr @_(ptr noundef nonnull @.str.3) #7
  call void (ptr, ...) %237(ptr noundef %238, ptr noundef nonnull %0, i32 noundef %23) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

239:                                              ; preds = %234
  %240 = load i8, ptr %88, align 1, !tbaa !14
  %241 = zext i8 %240 to i32
  %242 = shl nuw nsw i32 %241, 12
  %243 = getelementptr inbounds i8, ptr %88, i64 1
  %244 = load i8, ptr %243, align 1, !tbaa !14
  %245 = zext i8 %244 to i32
  %246 = shl nuw nsw i32 %245, 8
  %247 = add nuw nsw i32 %246, %242
  %248 = getelementptr inbounds i8, ptr %88, i64 2
  %249 = load i8, ptr %248, align 1, !tbaa !14
  %250 = zext i8 %249 to i32
  %251 = shl nuw nsw i32 %250, 4
  %252 = add nuw nsw i32 %247, %251
  %253 = getelementptr inbounds i8, ptr %88, i64 3
  %254 = load i8, ptr %253, align 1, !tbaa !14
  %255 = zext i8 %254 to i32
  %256 = add nuw nsw i32 %252, %255
  %257 = getelementptr inbounds i8, ptr %88, i64 4
  %258 = load i8, ptr %257, align 1, !tbaa !14
  %259 = zext i8 %258 to i32
  %260 = shl nuw nsw i32 %259, 12
  %261 = getelementptr inbounds i8, ptr %88, i64 5
  %262 = load i8, ptr %261, align 1, !tbaa !14
  %263 = zext i8 %262 to i32
  %264 = shl nuw nsw i32 %263, 8
  %265 = getelementptr inbounds i8, ptr %88, i64 6
  %266 = load i8, ptr %265, align 1, !tbaa !14
  %267 = zext i8 %266 to i32
  %268 = getelementptr inbounds i8, ptr %88, i64 7
  %269 = load i8, ptr %268, align 1, !tbaa !14
  %270 = zext i8 %269 to i32
  %271 = load i32, ptr %0, align 4, !tbaa !5
  %272 = add nuw nsw i32 %256, %267
  %273 = shl nuw nsw i32 %272, 4
  %274 = add nuw nsw i32 %260, -3565104
  %275 = add nuw nsw i32 %274, %264
  %276 = add nuw nsw i32 %275, %270
  %277 = add i32 %276, %271
  %278 = add i32 %277, %273
  store i32 %278, ptr %0, align 4, !tbaa !5
  br label %374

279:                                              ; preds = %165
  %280 = icmp eq i32 %56, 2
  br i1 %280, label %284, label %281

281:                                              ; preds = %279
  %282 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %283 = call ptr @_(ptr noundef nonnull @.str.4) #7
  call void (ptr, ...) %282(ptr noundef %283, ptr noundef nonnull %0, i32 noundef %23) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

284:                                              ; preds = %279
  %285 = load i8, ptr %88, align 1, !tbaa !14
  %286 = zext i8 %285 to i32
  %287 = shl nuw nsw i32 %286, 12
  %288 = getelementptr inbounds i8, ptr %88, i64 1
  %289 = load i8, ptr %288, align 1, !tbaa !14
  %290 = zext i8 %289 to i32
  %291 = shl nuw nsw i32 %290, 8
  %292 = add nuw nsw i32 %291, %287
  %293 = getelementptr inbounds i8, ptr %88, i64 2
  %294 = load i8, ptr %293, align 1, !tbaa !14
  %295 = zext i8 %294 to i32
  %296 = shl nuw nsw i32 %295, 4
  %297 = add nuw nsw i32 %292, %296
  %298 = getelementptr inbounds i8, ptr %88, i64 3
  %299 = load i8, ptr %298, align 1, !tbaa !14
  %300 = zext i8 %299 to i32
  %301 = add nuw nsw i32 %297, %300
  %302 = shl i32 %301, 16
  %303 = add i32 %302, -858783744
  br label %374

304:                                              ; preds = %165
  switch i32 %55, label %305 [
    i32 818, label %308
    i32 820, label %330
  ]

305:                                              ; preds = %304
  %306 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %307 = call ptr @_(ptr noundef nonnull @.str.5) #7
  call void (ptr, ...) %306(ptr noundef %307, ptr noundef nonnull %0, i32 noundef %23) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

308:                                              ; preds = %304
  %309 = load i8, ptr %88, align 1, !tbaa !14
  %310 = zext i8 %309 to i32
  %311 = shl nuw nsw i32 %310, 12
  %312 = getelementptr inbounds i8, ptr %88, i64 1
  %313 = load i8, ptr %312, align 1, !tbaa !14
  %314 = zext i8 %313 to i32
  %315 = shl nuw nsw i32 %314, 8
  %316 = add nuw nsw i32 %315, %311
  %317 = getelementptr inbounds i8, ptr %88, i64 2
  %318 = load i8, ptr %317, align 1, !tbaa !14
  %319 = zext i8 %318 to i32
  %320 = shl nuw nsw i32 %319, 4
  %321 = add nuw nsw i32 %316, %320
  %322 = getelementptr inbounds i8, ptr %88, i64 3
  %323 = load i8, ptr %322, align 1, !tbaa !14
  %324 = zext i8 %323 to i32
  %325 = add nuw nsw i32 %321, %324
  %326 = shl i32 %325, 16
  %327 = load i32, ptr %0, align 4, !tbaa !5
  %328 = add i32 %327, -858783744
  %329 = add i32 %328, %326
  br label %369

330:                                              ; preds = %304
  %331 = load i8, ptr %88, align 1, !tbaa !14
  %332 = zext i8 %331 to i32
  %333 = shl nuw nsw i32 %332, 12
  %334 = getelementptr inbounds i8, ptr %88, i64 1
  %335 = load i8, ptr %334, align 1, !tbaa !14
  %336 = zext i8 %335 to i32
  %337 = shl nuw nsw i32 %336, 8
  %338 = add nuw nsw i32 %337, %333
  %339 = getelementptr inbounds i8, ptr %88, i64 2
  %340 = load i8, ptr %339, align 1, !tbaa !14
  %341 = zext i8 %340 to i32
  %342 = shl nuw nsw i32 %341, 4
  %343 = add nuw nsw i32 %338, %342
  %344 = getelementptr inbounds i8, ptr %88, i64 3
  %345 = load i8, ptr %344, align 1, !tbaa !14
  %346 = zext i8 %345 to i32
  %347 = add nuw nsw i32 %343, %346
  %348 = shl i32 %347, 16
  %349 = getelementptr inbounds i8, ptr %88, i64 4
  %350 = load i8, ptr %349, align 1, !tbaa !14
  %351 = zext i8 %350 to i32
  %352 = shl nuw nsw i32 %351, 12
  %353 = getelementptr inbounds i8, ptr %88, i64 5
  %354 = load i8, ptr %353, align 1, !tbaa !14
  %355 = zext i8 %354 to i32
  %356 = shl nuw nsw i32 %355, 8
  %357 = getelementptr inbounds i8, ptr %88, i64 6
  %358 = load i8, ptr %357, align 1, !tbaa !14
  %359 = zext i8 %358 to i32
  %360 = shl nuw nsw i32 %359, 4
  %361 = getelementptr inbounds i8, ptr %88, i64 7
  %362 = load i8, ptr %361, align 1, !tbaa !14
  %363 = zext i8 %362 to i32
  %364 = add nuw nsw i32 %352, -858993456
  %365 = add nuw nsw i32 %364, %356
  %366 = add i32 %365, %348
  %367 = add i32 %366, %360
  %368 = add i32 %367, %363
  br label %369

369:                                              ; preds = %330, %308
  %370 = phi i32 [ %368, %330 ], [ %329, %308 ]
  store i32 %370, ptr %0, align 4, !tbaa !5
  br label %374

371:                                              ; preds = %165
  %372 = load ptr, ptr @_bfd_error_handler, align 8, !tbaa !18
  %373 = call ptr @_(ptr noundef nonnull @.str.6) #7
  call void (ptr, ...) %372(ptr noundef %373, ptr noundef nonnull %0, i32 noundef %23, i32 noundef %78) #7
  call void @bfd_set_error(i32 noundef 1) #7
  br label %374

374:                                              ; preds = %199, %214, %239, %284, %369, %178, %176, %206, %208, %86, %83, %30, %371, %305, %281, %236, %211, %155, %103, %43
  %375 = phi i64 [ %16, %43 ], [ %87, %103 ], [ %87, %155 ], [ %87, %371 ], [ %87, %305 ], [ %87, %281 ], [ %87, %236 ], [ %87, %211 ], [ %16, %30 ], [ %16, %83 ], [ %87, %86 ], [ %87, %208 ], [ %87, %206 ], [ %87, %176 ], [ %87, %178 ], [ %87, %369 ], [ %87, %284 ], [ %87, %239 ], [ %87, %214 ], [ %87, %199 ]
  %376 = phi ptr [ %17, %43 ], [ %88, %103 ], [ %88, %155 ], [ %88, %371 ], [ %88, %305 ], [ %88, %281 ], [ %88, %236 ], [ %88, %211 ], [ %17, %30 ], [ null, %83 ], [ %88, %86 ], [ %88, %208 ], [ %88, %206 ], [ %88, %176 ], [ %88, %178 ], [ %88, %369 ], [ %88, %284 ], [ %88, %239 ], [ %88, %214 ], [ %88, %199 ]
  %377 = phi ptr [ %19, %43 ], [ %19, %103 ], [ %19, %155 ], [ %19, %371 ], [ %19, %305 ], [ %19, %281 ], [ %19, %236 ], [ %19, %211 ], [ %19, %30 ], [ %19, %83 ], [ %19, %86 ], [ %19, %208 ], [ %19, %206 ], [ %19, %176 ], [ %19, %178 ], [ null, %369 ], [ null, %284 ], [ null, %239 ], [ null, %214 ], [ %200, %199 ]
  %378 = phi i32 [ %20, %43 ], [ %20, %103 ], [ %20, %155 ], [ %20, %371 ], [ %20, %305 ], [ %20, %281 ], [ %20, %236 ], [ %20, %211 ], [ %20, %30 ], [ %20, %83 ], [ %20, %86 ], [ %20, %208 ], [ %20, %206 ], [ %20, %176 ], [ %20, %178 ], [ %20, %369 ], [ %303, %284 ], [ %20, %239 ], [ %20, %214 ], [ %20, %199 ]
  %379 = phi i32 [ %21, %43 ], [ %21, %103 ], [ %21, %155 ], [ %21, %371 ], [ %21, %305 ], [ %21, %281 ], [ %21, %236 ], [ %21, %211 ], [ %21, %30 ], [ %21, %83 ], [ %21, %86 ], [ %21, %208 ], [ %21, %206 ], [ %21, %176 ], [ %21, %178 ], [ %21, %369 ], [ %21, %284 ], [ %21, %239 ], [ %233, %214 ], [ %21, %199 ]
  %380 = phi i32 [ 2, %43 ], [ 2, %103 ], [ 2, %155 ], [ 2, %371 ], [ 2, %305 ], [ 2, %281 ], [ 2, %236 ], [ 2, %211 ], [ 2, %30 ], [ 2, %83 ], [ 2, %86 ], [ 1, %208 ], [ 1, %206 ], [ 0, %176 ], [ 0, %178 ], [ 0, %369 ], [ 0, %284 ], [ 0, %239 ], [ 0, %214 ], [ %201, %199 ]
  call void @llvm.lifetime.end.p0(i64 8, ptr nonnull %3) #7
  switch i32 %380, label %392 [
    i32 0, label %15
    i32 2, label %386
  ], !llvm.loop !11

381:                                              ; preds = %24
  %382 = load i32, ptr %2, align 4, !tbaa !10
  %383 = icmp eq i32 %382, 0
  br i1 %383, label %384, label %386

384:                                              ; preds = %381
  %385 = icmp eq ptr %17, null
  br i1 %385, label %392, label %389

386:                                              ; preds = %374, %381, %1, %28
  %387 = phi ptr [ null, %1 ], [ %17, %28 ], [ %17, %381 ], [ %376, %374 ]
  %388 = icmp eq ptr %387, null
  br i1 %388, label %392, label %389

389:                                              ; preds = %386, %384
  %390 = phi ptr [ %17, %384 ], [ %387, %386 ]
  %391 = phi i32 [ 1, %384 ], [ 0, %386 ]
  call void @free(ptr noundef %390) #7
  br label %392

392:                                              ; preds = %374, %389, %386, %384
  %393 = phi i32 [ 1, %384 ], [ 0, %386 ], [ %391, %389 ], [ 1, %374 ]
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %2) #7
  ret i32 %393
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

declare i32 @bfd_seek(ptr noundef, i64 noundef, i32 noundef) local_unnamed_addr #2

declare i32 @ihex_get_byte(ptr noundef, ptr noundef) local_unnamed_addr #2

declare void @ihex_bad_byte(ptr noundef, i32 noundef, i32 noundef, i32 noundef) local_unnamed_addr #2

declare i64 @bfd_tell(ptr noundef) local_unnamed_addr #2

declare i32 @bfd_bread(ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #2

declare ptr @bfd_realloc(ptr noundef, i32 noundef) local_unnamed_addr #2

declare ptr @_(ptr noundef) local_unnamed_addr #2

declare void @bfd_set_error(i32 noundef) local_unnamed_addr #2

; Function Attrs: nofree nounwind
declare noundef i32 @sprintf(ptr noalias nocapture noundef writeonly, ptr nocapture noundef readonly, ...) local_unnamed_addr #3

declare i32 @bfd_count_sections(ptr noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nofree nounwind willreturn memory(argmem: read)
declare i64 @strlen(ptr nocapture noundef) local_unnamed_addr #4

declare ptr @bfd_alloc(ptr noundef, i32 noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nofree nounwind willreturn memory(argmem: readwrite)
declare ptr @strcpy(ptr noalias noundef returned writeonly, ptr noalias nocapture noundef readonly) local_unnamed_addr #5

declare ptr @bfd_make_section_with_flags(ptr noundef, ptr noundef, i32 noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite)
declare void @free(ptr allocptr nocapture noundef) local_unnamed_addr #6

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { nofree nounwind "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { mustprogress nofree nounwind willreturn memory(argmem: read) "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #5 = { mustprogress nofree nounwind willreturn memory(argmem: readwrite) "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #6 = { mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #7 = { nounwind }
attributes #8 = { nounwind willreturn memory(read) }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !7, i64 0}
!6 = !{!"bfd", !7, i64 0}
!7 = !{!"int", !8, i64 0}
!8 = !{!"omnipotent char", !9, i64 0}
!9 = !{!"Simple C/C++ TBAA"}
!10 = !{!7, !7, i64 0}
!11 = distinct !{!11, !12, !13}
!12 = !{!"llvm.loop.mustprogress"}
!13 = !{!"llvm.loop.unroll.disable"}
!14 = !{!8, !8, i64 0}
!15 = distinct !{!15, !12, !13}
!16 = distinct !{!16, !12, !13}
!17 = distinct !{!17, !12, !13}
!18 = !{!19, !19, i64 0}
!19 = !{!"any pointer", !8, i64 0}
!20 = !{!21, !7, i64 0}
!21 = !{!"asection", !7, i64 0, !7, i64 4, !7, i64 8, !22, i64 16}
!22 = !{!"long", !8, i64 0}
!23 = !{!21, !7, i64 8}
!24 = !{!21, !7, i64 4}
!25 = !{!21, !22, i64 16}
