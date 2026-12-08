; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10084-t8yxlnlh/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10084-t8yxlnlh/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.recurse_check = type { ptr, ptr }

@llvm.compiler.used = appending global [1 x ptr] [ptr @find_fixedlength], section "llvm.metadata"

; Function Attrs: nofree nosync nounwind memory(read, inaccessiblemem: none) uwtable
define internal i32 @find_fixedlength(ptr noundef %0, i32 noundef %1, i32 noundef %2, ptr noundef %3, ptr noundef %4) #0 {
  %6 = alloca %struct.recurse_check, align 8
  call void @llvm.lifetime.start.p0(i64 16, ptr nonnull %6) #2
  %7 = getelementptr inbounds i8, ptr %0, i64 3
  %8 = icmp eq i32 %2, 0
  %9 = icmp eq ptr %4, null
  %10 = getelementptr inbounds %struct.recurse_check, ptr %6, i64 0, i32 1
  %11 = getelementptr inbounds %struct.recurse_check, ptr %4, i64 0, i32 1
  br label %12

12:                                               ; preds = %153, %5
  %13 = phi i32 [ 0, %5 ], [ %154, %153 ]
  %14 = phi ptr [ %7, %5 ], [ %155, %153 ]
  %15 = phi i32 [ -1, %5 ], [ %156, %153 ]
  %16 = phi i32 [ undef, %5 ], [ %157, %153 ]
  %17 = load i8, ptr %14, align 1, !tbaa !5
  switch i8 %17, label %151 [
    i8 0, label %19
    i8 1, label %19
    i8 2, label %19
    i8 3, label %19
    i8 4, label %19
    i8 5, label %36
    i8 6, label %36
    i8 7, label %36
    i8 8, label %36
    i8 9, label %36
    i8 10, label %45
    i8 11, label %18
    i8 12, label %18
    i8 13, label %18
    i8 14, label %18
    i8 15, label %96
    i8 16, label %96
    i8 17, label %96
    i8 18, label %96
    i8 19, label %152
    i8 20, label %152
    i8 21, label %152
    i8 22, label %152
    i8 23, label %152
    i8 24, label %152
    i8 25, label %152
    i8 26, label %152
    i8 27, label %152
    i8 28, label %152
    i8 29, label %152
    i8 30, label %152
    i8 31, label %152
    i8 32, label %152
    i8 33, label %152
    i8 34, label %152
    i8 35, label %152
    i8 36, label %152
    i8 37, label %152
    i8 38, label %152
    i8 39, label %152
    i8 40, label %152
    i8 41, label %152
    i8 42, label %152
    i8 43, label %101
    i8 44, label %101
    i8 45, label %101
    i8 46, label %101
    i8 47, label %104
    i8 48, label %104
    i8 49, label %104
    i8 50, label %104
    i8 51, label %110
    i8 52, label %122
    i8 53, label %122
    i8 54, label %124
    i8 55, label %124
    i8 56, label %124
    i8 57, label %124
    i8 58, label %124
    i8 59, label %124
    i8 60, label %124
    i8 61, label %124
    i8 62, label %124
    i8 63, label %124
    i8 64, label %124
    i8 65, label %124
    i8 66, label %153
    i8 67, label %128
    i8 68, label %128
    i8 69, label %128
    i8 78, label %150
    i8 79, label %150
    i8 80, label %150
    i8 81, label %150
    i8 82, label %150
    i8 83, label %150
    i8 84, label %150
    i8 85, label %150
    i8 86, label %150
    i8 87, label %150
    i8 88, label %150
    i8 89, label %150
    i8 90, label %150
    i8 91, label %150
    i8 92, label %150
    i8 93, label %150
    i8 94, label %150
    i8 95, label %150
    i8 96, label %150
    i8 97, label %150
    i8 98, label %150
    i8 99, label %150
    i8 100, label %150
    i8 101, label %150
    i8 102, label %150
    i8 103, label %150
    i8 104, label %150
    i8 105, label %150
    i8 106, label %150
    i8 107, label %150
    i8 108, label %150
    i8 109, label %150
    i8 110, label %150
    i8 111, label %150
    i8 112, label %150
    i8 113, label %150
    i8 114, label %150
    i8 115, label %150
    i8 116, label %150
    i8 117, label %150
    i8 118, label %150
    i8 119, label %150
    i8 120, label %150
    i8 121, label %150
    i8 122, label %150
    i8 123, label %150
    i8 124, label %150
    i8 125, label %150
    i8 126, label %150
    i8 127, label %150
    i8 -128, label %150
    i8 -127, label %150
    i8 -126, label %150
    i8 -125, label %150
    i8 -124, label %150
    i8 -123, label %150
    i8 -122, label %150
    i8 -121, label %150
    i8 -120, label %150
    i8 -119, label %150
    i8 -118, label %150
    i8 -117, label %150
    i8 -116, label %150
    i8 -115, label %150
    i8 -114, label %150
    i8 -113, label %150
    i8 -112, label %150
    i8 -111, label %150
    i8 -110, label %150
    i8 -109, label %150
    i8 -108, label %150
    i8 -107, label %150
    i8 -106, label %150
    i8 -105, label %150
    i8 -104, label %150
    i8 -103, label %150
    i8 -102, label %150
    i8 -101, label %150
  ]

18:                                               ; preds = %12, %12, %12, %12
  br label %86

19:                                               ; preds = %12, %12, %12, %12, %12
  %20 = icmp eq i8 %17, 0
  %21 = select i1 %20, i64 2, i64 0
  %22 = getelementptr inbounds i8, ptr %14, i64 %21
  %23 = call i32 @find_fixedlength(ptr noundef %22, i32 noundef %1, i32 noundef %2, ptr noundef %3, ptr noundef %4)
  %24 = icmp slt i32 %23, 0
  br i1 %24, label %153, label %25

25:                                               ; preds = %19, %25
  %26 = phi ptr [ %30, %25 ], [ %14, %19 ]
  %27 = getelementptr inbounds i8, ptr %26, i64 1
  %28 = load i8, ptr %27, align 1, !tbaa !5
  %29 = zext i8 %28 to i64
  %30 = getelementptr inbounds i8, ptr %26, i64 %29
  %31 = load i8, ptr %30, align 1, !tbaa !5
  %32 = icmp eq i8 %31, 5
  br i1 %32, label %25, label %33, !llvm.loop !8

33:                                               ; preds = %25
  %34 = add nsw i32 %23, %13
  %35 = getelementptr inbounds i8, ptr %30, i64 3
  br label %153

36:                                               ; preds = %12, %12, %12, %12, %12
  %37 = icmp slt i32 %15, 0
  br i1 %37, label %40, label %38

38:                                               ; preds = %36
  %39 = icmp eq i32 %15, %13
  br i1 %39, label %40, label %153

40:                                               ; preds = %36, %38
  %41 = phi i32 [ %15, %38 ], [ %13, %36 ]
  %42 = icmp eq i8 %17, 5
  br i1 %42, label %43, label %153

43:                                               ; preds = %40
  %44 = getelementptr inbounds i8, ptr %14, i64 3
  br label %153

45:                                               ; preds = %12
  br i1 %8, label %153, label %46

46:                                               ; preds = %45
  %47 = load ptr, ptr %3, align 8, !tbaa !11
  %48 = getelementptr inbounds i8, ptr %14, i64 1
  %49 = load i8, ptr %48, align 1, !tbaa !5
  %50 = zext i8 %49 to i64
  %51 = getelementptr inbounds i8, ptr %47, i64 %50
  br label %52

52:                                               ; preds = %52, %46
  %53 = phi ptr [ %51, %46 ], [ %57, %52 ]
  %54 = getelementptr inbounds i8, ptr %53, i64 1
  %55 = load i8, ptr %54, align 1, !tbaa !5
  %56 = zext i8 %55 to i64
  %57 = getelementptr inbounds i8, ptr %53, i64 %56
  %58 = load i8, ptr %57, align 1, !tbaa !5
  %59 = icmp eq i8 %58, 5
  br i1 %59, label %52, label %60, !llvm.loop !14

60:                                               ; preds = %52
  %61 = icmp ugt ptr %14, %51
  %62 = icmp ult ptr %14, %57
  %63 = and i1 %61, %62
  br i1 %63, label %153, label %64

64:                                               ; preds = %60
  br i1 %9, label %76, label %65

65:                                               ; preds = %64
  %66 = load ptr, ptr %11, align 8, !tbaa !15
  %67 = icmp eq ptr %66, %51
  br i1 %67, label %76, label %72

68:                                               ; preds = %72
  %69 = getelementptr inbounds %struct.recurse_check, ptr %74, i64 0, i32 1
  %70 = load ptr, ptr %69, align 8, !tbaa !15
  %71 = icmp eq ptr %70, %51
  br i1 %71, label %76, label %72, !llvm.loop !17

72:                                               ; preds = %65, %68
  %73 = phi ptr [ %74, %68 ], [ %4, %65 ]
  %74 = load ptr, ptr %73, align 8, !tbaa !18
  %75 = icmp eq ptr %74, null
  br i1 %75, label %76, label %68, !llvm.loop !17

76:                                               ; preds = %68, %72, %65, %64
  %77 = phi i1 [ %9, %64 ], [ %9, %65 ], [ %75, %72 ], [ %75, %68 ]
  %78 = phi i32 [ %16, %64 ], [ -1, %65 ], [ %16, %72 ], [ -1, %68 ]
  br i1 %77, label %79, label %153

79:                                               ; preds = %76
  store ptr %4, ptr %6, align 8, !tbaa !18
  store ptr %51, ptr %10, align 8, !tbaa !15
  %80 = getelementptr inbounds i8, ptr %51, i64 2
  %81 = call i32 @find_fixedlength(ptr noundef nonnull %80, i32 noundef %1, i32 noundef %2, ptr noundef nonnull %3, ptr noundef nonnull %6)
  %82 = icmp slt i32 %81, 0
  br i1 %82, label %153, label %83

83:                                               ; preds = %79
  %84 = add nsw i32 %81, %13
  %85 = getelementptr inbounds i8, ptr %14, i64 3
  br label %153

86:                                               ; preds = %18, %86
  %87 = phi ptr [ %91, %86 ], [ %14, %18 ]
  %88 = getelementptr inbounds i8, ptr %87, i64 1
  %89 = load i8, ptr %88, align 1, !tbaa !5
  %90 = zext i8 %89 to i64
  %91 = getelementptr inbounds i8, ptr %87, i64 %90
  %92 = load i8, ptr %91, align 1, !tbaa !5
  %93 = icmp eq i8 %92, 5
  br i1 %93, label %86, label %94, !llvm.loop !19

94:                                               ; preds = %86
  %95 = getelementptr inbounds i8, ptr %91, i64 3
  br label %153

96:                                               ; preds = %12, %12, %12, %12
  %97 = getelementptr inbounds i8, ptr %14, i64 1
  %98 = load i8, ptr %97, align 1, !tbaa !5
  %99 = zext i8 %98 to i64
  %100 = getelementptr inbounds i8, ptr %14, i64 %99
  br label %153

101:                                              ; preds = %12, %12, %12, %12
  %102 = add nsw i32 %13, 1
  %103 = getelementptr inbounds i8, ptr %14, i64 2
  br label %153

104:                                              ; preds = %12, %12, %12, %12
  %105 = getelementptr inbounds i8, ptr %14, i64 1
  %106 = load i8, ptr %105, align 1, !tbaa !5
  %107 = zext i8 %106 to i32
  %108 = add nsw i32 %13, %107
  %109 = getelementptr inbounds i8, ptr %14, i64 4
  br label %153

110:                                              ; preds = %12
  %111 = getelementptr inbounds i8, ptr %14, i64 1
  %112 = load i8, ptr %111, align 1, !tbaa !5
  %113 = zext i8 %112 to i32
  %114 = add nsw i32 %13, %113
  %115 = getelementptr inbounds i8, ptr %14, i64 3
  %116 = load i8, ptr %115, align 1, !tbaa !5
  %117 = and i8 %116, -2
  %118 = icmp eq i8 %117, 52
  %119 = select i1 %118, i64 2, i64 0
  %120 = getelementptr inbounds i8, ptr %14, i64 %119
  %121 = getelementptr inbounds i8, ptr %120, i64 4
  br label %153

122:                                              ; preds = %12, %12
  %123 = getelementptr inbounds i8, ptr %14, i64 2
  br label %124

124:                                              ; preds = %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %122
  %125 = phi ptr [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %14, %12 ], [ %123, %122 ]
  %126 = add nsw i32 %13, 1
  %127 = getelementptr inbounds i8, ptr %125, i64 1
  br label %153

128:                                              ; preds = %12, %12, %12
  %129 = icmp eq i8 %17, 69
  br i1 %129, label %130, label %135

130:                                              ; preds = %128
  %131 = getelementptr inbounds i8, ptr %14, i64 1
  %132 = load i8, ptr %131, align 1, !tbaa !5
  %133 = zext i8 %132 to i64
  %134 = getelementptr inbounds i8, ptr %14, i64 %133
  br label %135

135:                                              ; preds = %128, %130
  %136 = phi ptr [ %134, %130 ], [ poison, %128 ]
  %137 = load i8, ptr %136, align 1, !tbaa !5
  switch i8 %137, label %148 [
    i8 70, label %153
    i8 71, label %153
    i8 72, label %153
    i8 73, label %153
    i8 74, label %153
    i8 75, label %153
    i8 76, label %138
    i8 77, label %138
  ]

138:                                              ; preds = %135, %135
  %139 = getelementptr inbounds i8, ptr %136, i64 1
  %140 = load i8, ptr %139, align 1, !tbaa !5
  %141 = getelementptr inbounds i8, ptr %136, i64 3
  %142 = load i8, ptr %141, align 1, !tbaa !5
  %143 = icmp eq i8 %140, %142
  br i1 %143, label %144, label %153

144:                                              ; preds = %138
  %145 = zext i8 %140 to i32
  %146 = add nsw i32 %13, %145
  %147 = getelementptr inbounds i8, ptr %136, i64 5
  br label %153

148:                                              ; preds = %135
  %149 = add nsw i32 %13, 1
  br label %153

150:                                              ; preds = %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12
  br label %153

151:                                              ; preds = %12
  br label %153

152:                                              ; preds = %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12, %12
  br label %153

153:                                              ; preds = %33, %43, %83, %94, %96, %101, %104, %110, %124, %148, %144, %138, %135, %135, %135, %135, %135, %135, %12, %79, %60, %45, %40, %38, %19, %76, %152, %151, %150
  %154 = phi i32 [ %13, %151 ], [ %13, %150 ], [ %13, %76 ], [ %13, %19 ], [ %13, %38 ], [ %13, %40 ], [ %13, %45 ], [ %13, %60 ], [ %13, %79 ], [ %13, %12 ], [ %13, %135 ], [ %13, %135 ], [ %13, %135 ], [ %13, %135 ], [ %13, %135 ], [ %13, %135 ], [ %13, %138 ], [ %149, %148 ], [ %146, %144 ], [ %126, %124 ], [ %114, %110 ], [ %108, %104 ], [ %102, %101 ], [ %13, %96 ], [ %13, %94 ], [ %84, %83 ], [ 0, %43 ], [ %34, %33 ], [ %13, %152 ]
  %155 = phi ptr [ %14, %151 ], [ %14, %150 ], [ %14, %76 ], [ %14, %19 ], [ %14, %38 ], [ %14, %40 ], [ %14, %45 ], [ %14, %60 ], [ %14, %79 ], [ %14, %12 ], [ %136, %135 ], [ %136, %135 ], [ %136, %135 ], [ %136, %135 ], [ %136, %135 ], [ %136, %135 ], [ %136, %138 ], [ %136, %148 ], [ %147, %144 ], [ %127, %124 ], [ %121, %110 ], [ %109, %104 ], [ %103, %101 ], [ %100, %96 ], [ %95, %94 ], [ %85, %83 ], [ %44, %43 ], [ %35, %33 ], [ %14, %152 ]
  %156 = phi i32 [ %15, %151 ], [ %15, %150 ], [ %15, %76 ], [ %15, %19 ], [ %15, %38 ], [ %41, %40 ], [ %15, %45 ], [ %15, %60 ], [ %15, %79 ], [ %15, %12 ], [ %15, %135 ], [ %15, %135 ], [ %15, %135 ], [ %15, %135 ], [ %15, %135 ], [ %15, %135 ], [ %15, %138 ], [ %15, %148 ], [ %15, %144 ], [ %15, %124 ], [ %15, %110 ], [ %15, %104 ], [ %15, %101 ], [ %15, %96 ], [ %15, %94 ], [ %15, %83 ], [ %41, %43 ], [ %15, %33 ], [ %15, %152 ]
  %157 = phi i32 [ -4, %151 ], [ -1, %150 ], [ %78, %76 ], [ %23, %19 ], [ -1, %38 ], [ %41, %40 ], [ -3, %45 ], [ -1, %60 ], [ %81, %79 ], [ -2, %12 ], [ -1, %135 ], [ -1, %135 ], [ -1, %135 ], [ -1, %135 ], [ -1, %135 ], [ -1, %135 ], [ -1, %138 ], [ %16, %148 ], [ %16, %144 ], [ %16, %124 ], [ %16, %110 ], [ %16, %104 ], [ %16, %101 ], [ %16, %96 ], [ %16, %94 ], [ %78, %83 ], [ %16, %43 ], [ %16, %33 ], [ %16, %152 ]
  %158 = phi i1 [ false, %151 ], [ false, %150 ], [ false, %76 ], [ false, %19 ], [ false, %38 ], [ false, %40 ], [ false, %45 ], [ false, %60 ], [ false, %79 ], [ false, %12 ], [ false, %135 ], [ false, %135 ], [ false, %135 ], [ false, %135 ], [ false, %135 ], [ false, %135 ], [ false, %138 ], [ true, %148 ], [ true, %144 ], [ true, %124 ], [ true, %110 ], [ true, %104 ], [ true, %101 ], [ true, %96 ], [ true, %94 ], [ true, %83 ], [ true, %43 ], [ true, %33 ], [ true, %152 ]
  br i1 %158, label %12, label %159, !llvm.loop !20

159:                                              ; preds = %153
  call void @llvm.lifetime.end.p0(i64 16, ptr nonnull %6) #2
  ret i32 %157
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

attributes #0 = { nofree nosync nounwind memory(read, inaccessiblemem: none) uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { nounwind }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !6, i64 0}
!6 = !{!"omnipotent char", !7, i64 0}
!7 = !{!"Simple C/C++ TBAA"}
!8 = distinct !{!8, !9, !10}
!9 = !{!"llvm.loop.mustprogress"}
!10 = !{!"llvm.loop.unroll.disable"}
!11 = !{!12, !13, i64 0}
!12 = !{!"compile_data", !13, i64 0}
!13 = !{!"any pointer", !6, i64 0}
!14 = distinct !{!14, !9, !10}
!15 = !{!16, !13, i64 8}
!16 = !{!"recurse_check", !13, i64 0, !13, i64 8}
!17 = distinct !{!17, !9, !10}
!18 = !{!16, !13, i64 0}
!19 = distinct !{!19, !9, !10}
!20 = distinct !{!20, !10}
