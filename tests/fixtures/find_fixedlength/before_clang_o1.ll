; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10084-t8yxlnlh/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10084-t8yxlnlh/before.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

@llvm.compiler.used = appending global [1 x ptr] [ptr @find_fixedlength], section "llvm.metadata"

; Function Attrs: nofree nosync nounwind memory(read, inaccessiblemem: none) uwtable
define internal i32 @find_fixedlength(ptr noundef %0, i32 noundef %1, i32 noundef %2, ptr noundef %3) #0 {
  %5 = getelementptr inbounds i8, ptr %0, i64 3
  %6 = icmp eq i32 %2, 0
  br label %7

7:                                                ; preds = %131, %4
  %8 = phi i32 [ 0, %4 ], [ %132, %131 ]
  %9 = phi ptr [ %5, %4 ], [ %133, %131 ]
  %10 = phi i32 [ -1, %4 ], [ %134, %131 ]
  %11 = phi i32 [ undef, %4 ], [ %135, %131 ]
  %12 = load i8, ptr %9, align 1, !tbaa !5
  switch i8 %12, label %129 [
    i8 0, label %14
    i8 1, label %14
    i8 2, label %14
    i8 3, label %14
    i8 4, label %14
    i8 5, label %31
    i8 6, label %31
    i8 7, label %31
    i8 8, label %31
    i8 9, label %31
    i8 10, label %40
    i8 11, label %13
    i8 12, label %13
    i8 13, label %13
    i8 14, label %13
    i8 15, label %74
    i8 16, label %74
    i8 17, label %74
    i8 18, label %74
    i8 19, label %130
    i8 20, label %130
    i8 21, label %130
    i8 22, label %130
    i8 23, label %130
    i8 24, label %130
    i8 25, label %130
    i8 28, label %130
    i8 29, label %130
    i8 30, label %130
    i8 31, label %130
    i8 32, label %130
    i8 26, label %130
    i8 27, label %130
    i8 33, label %130
    i8 34, label %130
    i8 35, label %130
    i8 36, label %130
    i8 37, label %130
    i8 38, label %130
    i8 39, label %130
    i8 40, label %130
    i8 41, label %130
    i8 42, label %130
    i8 43, label %79
    i8 44, label %79
    i8 45, label %79
    i8 46, label %79
    i8 47, label %82
    i8 48, label %82
    i8 49, label %82
    i8 50, label %82
    i8 51, label %88
    i8 52, label %100
    i8 53, label %100
    i8 54, label %102
    i8 55, label %102
    i8 56, label %102
    i8 57, label %102
    i8 58, label %102
    i8 59, label %102
    i8 60, label %102
    i8 61, label %102
    i8 62, label %102
    i8 63, label %102
    i8 64, label %102
    i8 65, label %102
    i8 66, label %131
    i8 67, label %106
    i8 68, label %106
    i8 69, label %106
    i8 78, label %128
    i8 79, label %128
    i8 80, label %128
    i8 81, label %128
    i8 82, label %128
    i8 83, label %128
    i8 84, label %128
    i8 85, label %128
    i8 86, label %128
    i8 87, label %128
    i8 88, label %128
    i8 89, label %128
    i8 90, label %128
    i8 91, label %128
    i8 92, label %128
    i8 93, label %128
    i8 94, label %128
    i8 95, label %128
    i8 96, label %128
    i8 97, label %128
    i8 98, label %128
    i8 99, label %128
    i8 100, label %128
    i8 101, label %128
    i8 102, label %128
    i8 103, label %128
    i8 104, label %128
    i8 105, label %128
    i8 106, label %128
    i8 107, label %128
    i8 108, label %128
    i8 109, label %128
    i8 110, label %128
    i8 111, label %128
    i8 112, label %128
    i8 113, label %128
    i8 114, label %128
    i8 115, label %128
    i8 116, label %128
    i8 117, label %128
    i8 118, label %128
    i8 119, label %128
    i8 120, label %128
    i8 121, label %128
    i8 122, label %128
    i8 123, label %128
    i8 124, label %128
    i8 125, label %128
    i8 126, label %128
    i8 127, label %128
    i8 -128, label %128
    i8 -127, label %128
    i8 -126, label %128
    i8 -125, label %128
    i8 -124, label %128
    i8 -123, label %128
    i8 -122, label %128
    i8 -121, label %128
    i8 -120, label %128
    i8 -119, label %128
    i8 -118, label %128
    i8 -117, label %128
    i8 -116, label %128
    i8 -115, label %128
    i8 -114, label %128
    i8 -113, label %128
    i8 -112, label %128
    i8 -111, label %128
    i8 -110, label %128
    i8 -109, label %128
    i8 -108, label %128
    i8 -107, label %128
    i8 -106, label %128
    i8 -105, label %128
    i8 -104, label %128
    i8 -103, label %128
    i8 -102, label %128
    i8 -101, label %128
  ]

13:                                               ; preds = %7, %7, %7, %7
  br label %66

14:                                               ; preds = %7, %7, %7, %7, %7
  %15 = icmp eq i8 %12, 0
  %16 = select i1 %15, i64 2, i64 0
  %17 = getelementptr inbounds i8, ptr %9, i64 %16
  %18 = tail call i32 @find_fixedlength(ptr noundef %17, i32 noundef %1, i32 noundef %2, ptr noundef %3)
  %19 = icmp slt i32 %18, 0
  br i1 %19, label %131, label %20

20:                                               ; preds = %14, %20
  %21 = phi ptr [ %25, %20 ], [ %9, %14 ]
  %22 = getelementptr inbounds i8, ptr %21, i64 1
  %23 = load i8, ptr %22, align 1, !tbaa !5
  %24 = zext i8 %23 to i64
  %25 = getelementptr inbounds i8, ptr %21, i64 %24
  %26 = load i8, ptr %25, align 1, !tbaa !5
  %27 = icmp eq i8 %26, 5
  br i1 %27, label %20, label %28, !llvm.loop !8

28:                                               ; preds = %20
  %29 = add nsw i32 %18, %8
  %30 = getelementptr inbounds i8, ptr %25, i64 3
  br label %131

31:                                               ; preds = %7, %7, %7, %7, %7
  %32 = icmp slt i32 %10, 0
  br i1 %32, label %35, label %33

33:                                               ; preds = %31
  %34 = icmp eq i32 %10, %8
  br i1 %34, label %35, label %131

35:                                               ; preds = %31, %33
  %36 = phi i32 [ %10, %33 ], [ %8, %31 ]
  %37 = icmp eq i8 %12, 5
  br i1 %37, label %38, label %131

38:                                               ; preds = %35
  %39 = getelementptr inbounds i8, ptr %9, i64 3
  br label %131

40:                                               ; preds = %7
  br i1 %6, label %131, label %41

41:                                               ; preds = %40
  %42 = load ptr, ptr %3, align 8, !tbaa !11
  %43 = getelementptr inbounds i8, ptr %9, i64 1
  %44 = load i8, ptr %43, align 1, !tbaa !5
  %45 = zext i8 %44 to i64
  %46 = getelementptr inbounds i8, ptr %42, i64 %45
  br label %47

47:                                               ; preds = %47, %41
  %48 = phi ptr [ %46, %41 ], [ %52, %47 ]
  %49 = getelementptr inbounds i8, ptr %48, i64 1
  %50 = load i8, ptr %49, align 1, !tbaa !5
  %51 = zext i8 %50 to i64
  %52 = getelementptr inbounds i8, ptr %48, i64 %51
  %53 = load i8, ptr %52, align 1, !tbaa !5
  %54 = icmp eq i8 %53, 5
  br i1 %54, label %47, label %55, !llvm.loop !14

55:                                               ; preds = %47
  %56 = icmp ugt ptr %9, %46
  %57 = icmp ult ptr %9, %52
  %58 = and i1 %56, %57
  br i1 %58, label %131, label %59

59:                                               ; preds = %55
  %60 = getelementptr inbounds i8, ptr %46, i64 2
  %61 = tail call i32 @find_fixedlength(ptr noundef nonnull %60, i32 noundef %1, i32 noundef %2, ptr noundef nonnull %3)
  %62 = icmp slt i32 %61, 0
  br i1 %62, label %131, label %63

63:                                               ; preds = %59
  %64 = add nsw i32 %61, %8
  %65 = getelementptr inbounds i8, ptr %9, i64 3
  br label %131

66:                                               ; preds = %13, %66
  %67 = phi ptr [ %71, %66 ], [ %9, %13 ]
  %68 = getelementptr inbounds i8, ptr %67, i64 1
  %69 = load i8, ptr %68, align 1, !tbaa !5
  %70 = zext i8 %69 to i64
  %71 = getelementptr inbounds i8, ptr %67, i64 %70
  %72 = load i8, ptr %71, align 1, !tbaa !5
  %73 = icmp eq i8 %72, 5
  br i1 %73, label %66, label %131, !llvm.loop !15

74:                                               ; preds = %7, %7, %7, %7
  %75 = getelementptr inbounds i8, ptr %9, i64 1
  %76 = load i8, ptr %75, align 1, !tbaa !5
  %77 = zext i8 %76 to i64
  %78 = getelementptr inbounds i8, ptr %9, i64 %77
  br label %131

79:                                               ; preds = %7, %7, %7, %7
  %80 = add nsw i32 %8, 1
  %81 = getelementptr inbounds i8, ptr %9, i64 2
  br label %131

82:                                               ; preds = %7, %7, %7, %7
  %83 = getelementptr inbounds i8, ptr %9, i64 1
  %84 = load i8, ptr %83, align 1, !tbaa !5
  %85 = zext i8 %84 to i32
  %86 = add nsw i32 %8, %85
  %87 = getelementptr inbounds i8, ptr %9, i64 4
  br label %131

88:                                               ; preds = %7
  %89 = getelementptr inbounds i8, ptr %9, i64 1
  %90 = load i8, ptr %89, align 1, !tbaa !5
  %91 = zext i8 %90 to i32
  %92 = add nsw i32 %8, %91
  %93 = getelementptr inbounds i8, ptr %9, i64 3
  %94 = load i8, ptr %93, align 1, !tbaa !5
  %95 = and i8 %94, -2
  %96 = icmp eq i8 %95, 52
  %97 = select i1 %96, i64 2, i64 0
  %98 = getelementptr inbounds i8, ptr %9, i64 %97
  %99 = getelementptr inbounds i8, ptr %98, i64 4
  br label %131

100:                                              ; preds = %7, %7
  %101 = getelementptr inbounds i8, ptr %9, i64 2
  br label %102

102:                                              ; preds = %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %100
  %103 = phi ptr [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %9, %7 ], [ %101, %100 ]
  %104 = add nsw i32 %8, 1
  %105 = getelementptr inbounds i8, ptr %103, i64 1
  br label %131

106:                                              ; preds = %7, %7, %7
  %107 = icmp eq i8 %12, 69
  br i1 %107, label %108, label %113

108:                                              ; preds = %106
  %109 = getelementptr inbounds i8, ptr %9, i64 1
  %110 = load i8, ptr %109, align 1, !tbaa !5
  %111 = zext i8 %110 to i64
  %112 = getelementptr inbounds i8, ptr %9, i64 %111
  br label %113

113:                                              ; preds = %106, %108
  %114 = phi ptr [ %112, %108 ], [ poison, %106 ]
  %115 = load i8, ptr %114, align 1, !tbaa !5
  switch i8 %115, label %126 [
    i8 72, label %131
    i8 73, label %131
    i8 70, label %131
    i8 71, label %131
    i8 74, label %131
    i8 75, label %131
    i8 76, label %116
    i8 77, label %116
  ]

116:                                              ; preds = %113, %113
  %117 = getelementptr inbounds i8, ptr %114, i64 1
  %118 = load i8, ptr %117, align 1, !tbaa !5
  %119 = getelementptr inbounds i8, ptr %114, i64 3
  %120 = load i8, ptr %119, align 1, !tbaa !5
  %121 = icmp eq i8 %118, %120
  br i1 %121, label %122, label %131

122:                                              ; preds = %116
  %123 = zext i8 %118 to i32
  %124 = add nsw i32 %8, %123
  %125 = getelementptr inbounds i8, ptr %114, i64 5
  br label %131

126:                                              ; preds = %113
  %127 = add nsw i32 %8, 1
  br label %131

128:                                              ; preds = %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7
  br label %131

129:                                              ; preds = %7
  br label %131

130:                                              ; preds = %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7, %7
  br label %131

131:                                              ; preds = %66, %28, %38, %63, %74, %79, %82, %88, %102, %126, %122, %116, %113, %113, %113, %113, %113, %113, %7, %59, %55, %40, %35, %33, %14, %130, %129, %128
  %132 = phi i32 [ %8, %129 ], [ %8, %128 ], [ %8, %14 ], [ %8, %33 ], [ %8, %35 ], [ %8, %40 ], [ %8, %55 ], [ %8, %59 ], [ %8, %7 ], [ %8, %113 ], [ %8, %113 ], [ %8, %113 ], [ %8, %113 ], [ %8, %113 ], [ %8, %113 ], [ %8, %116 ], [ %127, %126 ], [ %124, %122 ], [ %104, %102 ], [ %92, %88 ], [ %86, %82 ], [ %80, %79 ], [ %8, %74 ], [ %64, %63 ], [ 0, %38 ], [ %29, %28 ], [ %8, %130 ], [ %8, %66 ]
  %133 = phi ptr [ %9, %129 ], [ %9, %128 ], [ %9, %14 ], [ %9, %33 ], [ %9, %35 ], [ %9, %40 ], [ %9, %55 ], [ %9, %59 ], [ %9, %7 ], [ %114, %113 ], [ %114, %113 ], [ %114, %113 ], [ %114, %113 ], [ %114, %113 ], [ %114, %113 ], [ %114, %116 ], [ %114, %126 ], [ %125, %122 ], [ %105, %102 ], [ %99, %88 ], [ %87, %82 ], [ %81, %79 ], [ %78, %74 ], [ %65, %63 ], [ %39, %38 ], [ %30, %28 ], [ %9, %130 ], [ %71, %66 ]
  %134 = phi i32 [ %10, %129 ], [ %10, %128 ], [ %10, %14 ], [ %10, %33 ], [ %36, %35 ], [ %10, %40 ], [ %10, %55 ], [ %10, %59 ], [ %10, %7 ], [ %10, %113 ], [ %10, %113 ], [ %10, %113 ], [ %10, %113 ], [ %10, %113 ], [ %10, %113 ], [ %10, %116 ], [ %10, %126 ], [ %10, %122 ], [ %10, %102 ], [ %10, %88 ], [ %10, %82 ], [ %10, %79 ], [ %10, %74 ], [ %10, %63 ], [ %36, %38 ], [ %10, %28 ], [ %10, %130 ], [ %10, %66 ]
  %135 = phi i32 [ -4, %129 ], [ -1, %128 ], [ %18, %14 ], [ -1, %33 ], [ %36, %35 ], [ -3, %40 ], [ -1, %55 ], [ %61, %59 ], [ -2, %7 ], [ -1, %113 ], [ -1, %113 ], [ -1, %113 ], [ -1, %113 ], [ -1, %113 ], [ -1, %113 ], [ -1, %116 ], [ %11, %126 ], [ %11, %122 ], [ %11, %102 ], [ %11, %88 ], [ %11, %82 ], [ %11, %79 ], [ %11, %74 ], [ %11, %63 ], [ %11, %38 ], [ %11, %28 ], [ %11, %130 ], [ %11, %66 ]
  %136 = phi i1 [ false, %129 ], [ false, %128 ], [ false, %14 ], [ false, %33 ], [ false, %35 ], [ false, %40 ], [ false, %55 ], [ false, %59 ], [ false, %7 ], [ false, %113 ], [ false, %113 ], [ false, %113 ], [ false, %113 ], [ false, %113 ], [ false, %113 ], [ false, %116 ], [ true, %126 ], [ true, %122 ], [ true, %102 ], [ true, %88 ], [ true, %82 ], [ true, %79 ], [ true, %74 ], [ true, %63 ], [ true, %38 ], [ true, %28 ], [ true, %130 ], [ true, %66 ]
  br i1 %136, label %7, label %137, !llvm.loop !16

137:                                              ; preds = %131
  ret i32 %135
}

attributes #0 = { nofree nosync nounwind memory(read, inaccessiblemem: none) uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }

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
!15 = distinct !{!15, !9, !10}
!16 = distinct !{!16, !10}
