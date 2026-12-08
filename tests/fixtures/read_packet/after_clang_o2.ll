; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10-rlwy7x_f/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10-rlwy7x_f/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.gss_buffer_desc_struct = type { i64, ptr }

@read_packet.len = internal unnamed_addr global i32 0, align 4
@read_packet.len_buf = internal global [4 x i8] zeroinitializer, align 4
@read_packet.len_buf_pos = internal unnamed_addr global i32 0, align 4
@read_packet.tmpbuf = internal unnamed_addr global ptr null, align 8
@read_packet.tmpbuf_pos = internal unnamed_addr global i32 0, align 4
@llvm.compiler.used = appending global [1 x ptr] [ptr @read_packet], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal noundef i32 @read_packet(i32 noundef %0, ptr nocapture noundef writeonly %1, i32 noundef %2, i32 noundef %3) #0 {
  %5 = icmp eq i32 %3, 0
  br i1 %5, label %7, label %6

6:                                                ; preds = %4
  store i32 0, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  br label %61

7:                                                ; preds = %4
  %8 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %9 = icmp slt i32 %8, 4
  br i1 %9, label %10, label %25

10:                                               ; preds = %7
  %11 = sext i32 %8 to i64
  %12 = getelementptr inbounds [4 x i8], ptr @read_packet.len_buf, i64 0, i64 %11
  %13 = sub nsw i32 4, %8
  %14 = zext nneg i32 %13 to i64
  %15 = tail call i32 @timed_read(i32 noundef %0, ptr noundef nonnull %12, i64 noundef %14, i32 noundef %2) #6
  switch i32 %15, label %22 [
    i32 -1, label %16
    i32 0, label %19
  ]

16:                                               ; preds = %10
  %17 = tail call ptr @__errno_location() #7
  %18 = load i32, ptr %17, align 4, !tbaa !5
  switch i32 %18, label %59 [
    i32 4, label %61
    i32 11, label %61
  ]

19:                                               ; preds = %10
  %20 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %21 = icmp eq i32 %20, 0
  br i1 %21, label %61, label %59

22:                                               ; preds = %10
  %23 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %24 = add nsw i32 %23, %15
  store i32 %24, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  br label %25

25:                                               ; preds = %22, %7
  %26 = phi i32 [ %24, %22 ], [ %8, %7 ]
  %27 = icmp eq i32 %26, 4
  br i1 %27, label %28, label %61

28:                                               ; preds = %25
  %29 = load i32, ptr @read_packet.len_buf, align 4, !tbaa !5
  %30 = tail call noundef i32 @llvm.bswap.i32(i32 %29)
  store i32 %30, ptr @read_packet.len, align 4, !tbaa !5
  %31 = icmp ugt i32 %30, 66048
  br i1 %31, label %59, label %32

32:                                               ; preds = %28
  %33 = load ptr, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %34 = icmp eq ptr %33, null
  br i1 %34, label %35, label %39

35:                                               ; preds = %32
  %36 = zext nneg i32 %30 to i64
  %37 = tail call noalias ptr @malloc(i64 noundef %36) #8
  store ptr %37, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %38 = icmp eq ptr %37, null
  br i1 %38, label %59, label %39

39:                                               ; preds = %35, %32
  %40 = phi ptr [ %37, %35 ], [ %33, %32 ]
  %41 = load i32, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %42 = sext i32 %41 to i64
  %43 = getelementptr inbounds i8, ptr %40, i64 %42
  %44 = sub i32 %30, %41
  %45 = zext i32 %44 to i64
  %46 = tail call i32 @timed_read(i32 noundef %0, ptr noundef nonnull %43, i64 noundef %45, i32 noundef %2) #6
  switch i32 %46, label %50 [
    i32 -1, label %47
    i32 0, label %59
  ]

47:                                               ; preds = %39
  %48 = tail call ptr @__errno_location() #7
  %49 = load i32, ptr %48, align 4, !tbaa !5
  switch i32 %49, label %59 [
    i32 4, label %61
    i32 11, label %61
  ]

50:                                               ; preds = %39
  %51 = load i32, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %52 = add nsw i32 %51, %46
  store i32 %52, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %53 = load i32, ptr @read_packet.len, align 4, !tbaa !5
  %54 = icmp eq i32 %52, %53
  br i1 %54, label %55, label %61

55:                                               ; preds = %50
  %56 = zext i32 %52 to i64
  store i64 %56, ptr %1, align 8, !tbaa !11
  %57 = load ptr, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %58 = getelementptr inbounds %struct.gss_buffer_desc_struct, ptr %1, i64 0, i32 1
  store ptr %57, ptr %58, align 8, !tbaa !14
  store i32 0, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  store i32 0, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  store i32 0, ptr @read_packet.len, align 4, !tbaa !5
  store ptr null, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  br label %61

59:                                               ; preds = %39, %47, %16, %35, %28, %19
  %60 = load ptr, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  tail call void @free(ptr noundef %60) #6
  store ptr null, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  br label %61

61:                                               ; preds = %50, %47, %47, %25, %19, %16, %16, %59, %55, %6
  %62 = phi i32 [ -2, %6 ], [ -1, %59 ], [ 1, %55 ], [ -2, %16 ], [ -2, %16 ], [ 0, %19 ], [ -2, %25 ], [ -2, %47 ], [ -2, %47 ], [ -2, %50 ]
  ret i32 %62
}

declare i32 @timed_read(i32 noundef, ptr noundef, i64 noundef, i32 noundef) local_unnamed_addr #1

; Function Attrs: mustprogress nofree nosync nounwind willreturn memory(none)
declare ptr @__errno_location() local_unnamed_addr #2

; Function Attrs: mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite)
declare noalias noundef ptr @malloc(i64 noundef) local_unnamed_addr #3

; Function Attrs: mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite)
declare void @free(ptr allocptr nocapture noundef) local_unnamed_addr #4

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i32 @llvm.bswap.i32(i32) #5

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { mustprogress nofree nosync nounwind willreturn memory(none) "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #5 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #6 = { nounwind }
attributes #7 = { nounwind willreturn memory(none) }
attributes #8 = { nounwind allocsize(0) }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !6, i64 0}
!6 = !{!"int", !7, i64 0}
!7 = !{!"omnipotent char", !8, i64 0}
!8 = !{!"Simple C/C++ TBAA"}
!9 = !{!10, !10, i64 0}
!10 = !{!"any pointer", !7, i64 0}
!11 = !{!12, !13, i64 0}
!12 = !{!"gss_buffer_desc_struct", !13, i64 0, !10, i64 8}
!13 = !{!"long", !7, i64 0}
!14 = !{!12, !10, i64 8}
