; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10095-tttel5nl/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10095-tttel5nl/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

@stderr = external local_unnamed_addr global ptr, align 8
@.str = private unnamed_addr constant [31 x i8] c"Bad read of audio track data.\0A\00", align 1
@.str.1 = private unnamed_addr constant [32 x i8] c"Bad write of audio track data.\0A\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @copyaudiodata], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define dso_local noundef zeroext i1 @copyaudiodata(ptr noundef %0, ptr noundef %1, i32 noundef %2) #0 {
  %4 = alloca i32, align 4
  %5 = tail call i32 @afGetVirtualFrameSize(ptr noundef %0, i32 noundef %2, i32 noundef 1) #7
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %4) #7
  %6 = sext i32 %5 to i64
  %7 = call zeroext i1 @multiplyCheckOverflow(i64 noundef 65536, i64 noundef %6, ptr noundef nonnull %4) #7
  br i1 %7, label %8, label %13

8:                                                ; preds = %3, %8
  %9 = phi i32 [ %10, %8 ], [ 65536, %3 ]
  %10 = sdiv i32 %9, 2
  %11 = sext i32 %10 to i64
  %12 = call zeroext i1 @multiplyCheckOverflow(i64 noundef %11, i64 noundef %6, ptr noundef nonnull %4) #7
  br i1 %12, label %8, label %13, !llvm.loop !5

13:                                               ; preds = %8, %3
  %14 = phi i64 [ 65536, %3 ], [ %11, %8 ]
  %15 = load i32, ptr %4, align 4, !tbaa !7
  %16 = sext i32 %15 to i64
  %17 = call noalias ptr @malloc(i64 noundef %16) #8
  %18 = call i64 @afGetFrameCount(ptr noundef %0, i32 noundef 0) #7
  %19 = icmp slt i64 %18, 1
  br i1 %19, label %38, label %23

20:                                               ; preds = %32
  %21 = add nsw i64 %33, %24
  %22 = icmp slt i64 %21, %18
  br i1 %22, label %23, label %38

23:                                               ; preds = %13, %20
  %24 = phi i64 [ %21, %20 ], [ 0, %13 ]
  %25 = sub nsw i64 %18, %24
  %26 = call i64 @llvm.smin.i64(i64 %25, i64 %14)
  %27 = call i64 @afReadFrames(ptr noundef %0, i32 noundef %2, ptr noundef %17, i64 noundef %26) #7
  %28 = icmp slt i64 %27, %26
  br i1 %28, label %29, label %32

29:                                               ; preds = %23
  %30 = load ptr, ptr @stderr, align 8, !tbaa !11
  %31 = call i64 @fwrite(ptr nonnull @.str, i64 30, i64 1, ptr %30) #9
  br label %38

32:                                               ; preds = %23
  %33 = call i64 @afWriteFrames(ptr noundef %1, i32 noundef %2, ptr noundef %17, i64 noundef %27) #7
  %34 = icmp slt i64 %33, %27
  br i1 %34, label %35, label %20

35:                                               ; preds = %32
  %36 = load ptr, ptr @stderr, align 8, !tbaa !11
  %37 = call i64 @fwrite(ptr nonnull @.str.1, i64 31, i64 1, ptr %36) #9
  br label %38

38:                                               ; preds = %20, %13, %35, %29
  %39 = phi i1 [ false, %35 ], [ false, %29 ], [ true, %13 ], [ true, %20 ]
  call void @free(ptr noundef %17) #7
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %4) #7
  ret i1 %39
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

declare i32 @afGetVirtualFrameSize(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #2

declare zeroext i1 @multiplyCheckOverflow(i64 noundef, i64 noundef, ptr noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite)
declare noalias noundef ptr @malloc(i64 noundef) local_unnamed_addr #3

declare i64 @afGetFrameCount(ptr noundef, i32 noundef) local_unnamed_addr #2

declare i64 @afReadFrames(ptr noundef, i32 noundef, ptr noundef, i64 noundef) local_unnamed_addr #2

declare i64 @afWriteFrames(ptr noundef, i32 noundef, ptr noundef, i64 noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite)
declare void @free(ptr allocptr nocapture noundef) local_unnamed_addr #4

; Function Attrs: nofree nounwind
declare noundef i64 @fwrite(ptr nocapture noundef, i64 noundef, i64 noundef, ptr nocapture noundef) local_unnamed_addr #5

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i64 @llvm.smin.i64(i64, i64) #6

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #5 = { nofree nounwind }
attributes #6 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #7 = { nounwind }
attributes #8 = { nounwind allocsize(0) }
attributes #9 = { cold }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = distinct !{!5, !6}
!6 = !{!"llvm.loop.mustprogress"}
!7 = !{!8, !8, i64 0}
!8 = !{!"int", !9, i64 0}
!9 = !{!"omnipotent char", !10, i64 0}
!10 = !{!"Simple C/C++ TBAA"}
!11 = !{!12, !12, i64 0}
!12 = !{!"any pointer", !9, i64 0}
