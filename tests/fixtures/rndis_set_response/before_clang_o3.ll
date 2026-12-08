; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/before.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.rndis_set_msg_type = type { i32, i32, i32, i32, i32, i32 }
%struct.rndis_set_cmplt_type = type { i32, i32, i32, i32 }

@llvm.compiler.used = appending global [1 x ptr] [ptr @rndis_set_response], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal noundef i32 @rndis_set_response(ptr noundef %0, ptr noundef %1, i32 noundef %2) #0 {
  %4 = tail call ptr @rndis_queue_response(ptr noundef %0, i32 noundef 16) #2
  %5 = icmp eq ptr %4, null
  br i1 %5, label %27, label %6

6:                                                ; preds = %3
  %7 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %1, i64 0, i32 5
  %8 = load i32, ptr %7, align 4, !tbaa !5
  %9 = add i32 %8, 8
  %10 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %1, i64 0, i32 4
  %11 = load i32, ptr %10, align 4, !tbaa !10
  %12 = add i32 %9, %11
  %13 = icmp ugt i32 %12, %2
  br i1 %13, label %27, label %14

14:                                               ; preds = %6
  %15 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %1, i64 0, i32 3
  %16 = load i32, ptr %15, align 4, !tbaa !11
  %17 = zext i32 %9 to i64
  %18 = getelementptr inbounds i8, ptr %1, i64 %17
  %19 = tail call i32 @ndis_set(ptr noundef %0, i32 noundef %16, ptr noundef %18, i32 noundef %11) #2
  store i32 -2147483646, ptr %4, align 4, !tbaa !12
  %20 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %1, i64 0, i32 2
  %21 = load i32, ptr %20, align 4, !tbaa !14
  %22 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %4, i64 0, i32 2
  store i32 %21, ptr %22, align 4, !tbaa !15
  %23 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %4, i64 0, i32 1
  store i32 16, ptr %23, align 4, !tbaa !16
  %24 = icmp slt i32 %19, 0
  %25 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %4, i64 0, i32 3
  %26 = select i1 %24, i32 -1073741824, i32 0
  store i32 %26, ptr %25, align 4, !tbaa !17
  br label %27

27:                                               ; preds = %14, %6, %3
  %28 = phi i32 [ -1, %3 ], [ -1, %6 ], [ 0, %14 ]
  ret i32 %28
}

declare ptr @rndis_queue_response(ptr noundef, i32 noundef) local_unnamed_addr #1

declare i32 @ndis_set(ptr noundef, i32 noundef, ptr noundef, i32 noundef) local_unnamed_addr #1

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { nounwind }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !7, i64 20}
!6 = !{!"", !7, i64 0, !7, i64 4, !7, i64 8, !7, i64 12, !7, i64 16, !7, i64 20}
!7 = !{!"int", !8, i64 0}
!8 = !{!"omnipotent char", !9, i64 0}
!9 = !{!"Simple C/C++ TBAA"}
!10 = !{!6, !7, i64 16}
!11 = !{!6, !7, i64 12}
!12 = !{!13, !7, i64 0}
!13 = !{!"", !7, i64 0, !7, i64 4, !7, i64 8, !7, i64 12}
!14 = !{!6, !7, i64 8}
!15 = !{!13, !7, i64 8}
!16 = !{!13, !7, i64 4}
!17 = !{!13, !7, i64 12}
