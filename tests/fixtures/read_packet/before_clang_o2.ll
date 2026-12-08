; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10-rlwy7x_f/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10-rlwy7x_f/before.c"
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
define internal i32 @read_packet(i32 noundef %0, ptr nocapture noundef writeonly %1, i32 noundef %2, i32 noundef %3) #0 {
  %5 = icmp eq i32 %3, 0
  br i1 %5, label %7, label %6

6:                                                ; preds = %4
  store i32 0, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  br label %68

7:                                                ; preds = %4
  %8 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %9 = icmp slt i32 %8, 4
  br i1 %9, label %10, label %30

10:                                               ; preds = %7
  %11 = sext i32 %8 to i64
  %12 = getelementptr inbounds [4 x i8], ptr @read_packet.len_buf, i64 0, i64 %11
  %13 = sub nsw i32 4, %8
  %14 = zext nneg i32 %13 to i64
  %15 = tail call i32 @timed_read(i32 noundef %0, ptr noundef nonnull %12, i64 noundef %14, i32 noundef %2) #5
  switch i32 %15, label %27 [
    i32 -1, label %16
    i32 0, label %23
  ]

16:                                               ; preds = %10
  %17 = tail call ptr @__errno_location() #6
  %18 = load i32, ptr %17, align 4, !tbaa !5
  %19 = icmp eq i32 %18, 4
  %20 = icmp eq i32 %18, 11
  %21 = or i1 %19, %20
  %22 = select i1 %21, i32 -2, i32 -1
  br label %68

23:                                               ; preds = %10
  %24 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %25 = icmp ne i32 %24, 0
  %26 = sext i1 %25 to i32
  br label %68

27:                                               ; preds = %10
  %28 = load i32, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  %29 = add nsw i32 %28, %15
  store i32 %29, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  br label %30

30:                                               ; preds = %27, %7
  %31 = phi i32 [ %29, %27 ], [ %8, %7 ]
  %32 = icmp eq i32 %31, 4
  br i1 %32, label %33, label %68

33:                                               ; preds = %30
  %34 = load i32, ptr @read_packet.len_buf, align 4, !tbaa !5
  %35 = tail call noundef i32 @llvm.bswap.i32(i32 %34)
  store i32 %35, ptr @read_packet.len, align 4, !tbaa !5
  %36 = icmp ugt i32 %35, 66048
  br i1 %36, label %68, label %37

37:                                               ; preds = %33
  %38 = load ptr, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %39 = icmp eq ptr %38, null
  br i1 %39, label %40, label %44

40:                                               ; preds = %37
  %41 = zext nneg i32 %35 to i64
  %42 = tail call noalias ptr @malloc(i64 noundef %41) #7
  store ptr %42, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %43 = icmp eq ptr %42, null
  br i1 %43, label %68, label %44

44:                                               ; preds = %40, %37
  %45 = phi ptr [ %42, %40 ], [ %38, %37 ]
  %46 = load i32, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %47 = sext i32 %46 to i64
  %48 = getelementptr inbounds i8, ptr %45, i64 %47
  %49 = sub i32 %35, %46
  %50 = zext i32 %49 to i64
  %51 = tail call i32 @timed_read(i32 noundef %0, ptr noundef nonnull %48, i64 noundef %50, i32 noundef %2) #5
  switch i32 %51, label %59 [
    i32 -1, label %52
    i32 0, label %68
  ]

52:                                               ; preds = %44
  %53 = tail call ptr @__errno_location() #6
  %54 = load i32, ptr %53, align 4, !tbaa !5
  %55 = icmp eq i32 %54, 4
  %56 = icmp eq i32 %54, 11
  %57 = or i1 %55, %56
  %58 = select i1 %57, i32 -2, i32 -1
  br label %68

59:                                               ; preds = %44
  %60 = load i32, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %61 = add nsw i32 %60, %51
  store i32 %61, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  %62 = load i32, ptr @read_packet.len, align 4, !tbaa !5
  %63 = icmp eq i32 %61, %62
  br i1 %63, label %64, label %68

64:                                               ; preds = %59
  %65 = zext i32 %61 to i64
  store i64 %65, ptr %1, align 8, !tbaa !11
  %66 = load ptr, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  %67 = getelementptr inbounds %struct.gss_buffer_desc_struct, ptr %1, i64 0, i32 1
  store ptr %66, ptr %67, align 8, !tbaa !14
  store i32 0, ptr @read_packet.tmpbuf_pos, align 4, !tbaa !5
  store i32 0, ptr @read_packet.len_buf_pos, align 4, !tbaa !5
  store i32 0, ptr @read_packet.len, align 4, !tbaa !5
  store ptr null, ptr @read_packet.tmpbuf, align 8, !tbaa !9
  br label %68

68:                                               ; preds = %52, %16, %59, %44, %40, %33, %30, %23, %64, %6
  %69 = phi i32 [ -2, %6 ], [ 1, %64 ], [ %26, %23 ], [ -2, %30 ], [ -1, %33 ], [ -1, %40 ], [ -1, %44 ], [ -2, %59 ], [ %22, %16 ], [ %58, %52 ]
  ret i32 %69
}

declare i32 @timed_read(i32 noundef, ptr noundef, i64 noundef, i32 noundef) local_unnamed_addr #1

; Function Attrs: mustprogress nofree nosync nounwind willreturn memory(none)
declare ptr @__errno_location() local_unnamed_addr #2

; Function Attrs: mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite)
declare noalias noundef ptr @malloc(i64 noundef) local_unnamed_addr #3

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i32 @llvm.bswap.i32(i32) #4

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { mustprogress nofree nosync nounwind willreturn memory(none) "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #5 = { nounwind }
attributes #6 = { nounwind willreturn memory(none) }
attributes #7 = { nounwind allocsize(0) }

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
