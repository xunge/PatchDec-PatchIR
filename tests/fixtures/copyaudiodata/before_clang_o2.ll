; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/10095-tttel5nl/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/10095-tttel5nl/before.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

@stderr = external local_unnamed_addr global ptr, align 8
@.str = private unnamed_addr constant [31 x i8] c"Bad read of audio track data.\0A\00", align 1
@.str.1 = private unnamed_addr constant [32 x i8] c"Bad write of audio track data.\0A\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @copyaudiodata], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define dso_local noundef zeroext i1 @copyaudiodata(ptr noundef %0, ptr noundef %1, i32 noundef %2) #0 {
  %4 = tail call i32 @afGetVirtualFrameSize(ptr noundef %0, i32 noundef %2, i32 noundef 1) #6
  %5 = shl nsw i32 %4, 16
  %6 = sext i32 %5 to i64
  %7 = tail call noalias ptr @malloc(i64 noundef %6) #7
  %8 = tail call i64 @afGetFrameCount(ptr noundef %0, i32 noundef 0) #6
  %9 = icmp slt i64 %8, 1
  br i1 %9, label %28, label %13

10:                                               ; preds = %22
  %11 = add nsw i64 %23, %14
  %12 = icmp slt i64 %11, %8
  br i1 %12, label %13, label %28

13:                                               ; preds = %3, %10
  %14 = phi i64 [ %11, %10 ], [ 0, %3 ]
  %15 = sub nsw i64 %8, %14
  %16 = tail call i64 @llvm.smin.i64(i64 %15, i64 65536)
  %17 = tail call i64 @afReadFrames(ptr noundef %0, i32 noundef %2, ptr noundef %7, i64 noundef %16) #6
  %18 = icmp slt i64 %17, %16
  br i1 %18, label %19, label %22

19:                                               ; preds = %13
  %20 = load ptr, ptr @stderr, align 8, !tbaa !5
  %21 = tail call i64 @fwrite(ptr nonnull @.str, i64 30, i64 1, ptr %20) #8
  br label %28

22:                                               ; preds = %13
  %23 = tail call i64 @afWriteFrames(ptr noundef %1, i32 noundef %2, ptr noundef %7, i64 noundef %17) #6
  %24 = icmp slt i64 %23, %17
  br i1 %24, label %25, label %10

25:                                               ; preds = %22
  %26 = load ptr, ptr @stderr, align 8, !tbaa !5
  %27 = tail call i64 @fwrite(ptr nonnull @.str.1, i64 31, i64 1, ptr %26) #8
  br label %28

28:                                               ; preds = %10, %3, %25, %19
  %29 = phi i1 [ false, %25 ], [ false, %19 ], [ true, %3 ], [ true, %10 ]
  tail call void @free(ptr noundef %7) #6
  ret i1 %29
}

declare i32 @afGetVirtualFrameSize(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #1

; Function Attrs: mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite)
declare noalias noundef ptr @malloc(i64 noundef) local_unnamed_addr #2

declare i64 @afGetFrameCount(ptr noundef, i32 noundef) local_unnamed_addr #1

declare i64 @afReadFrames(ptr noundef, i32 noundef, ptr noundef, i64 noundef) local_unnamed_addr #1

declare i64 @afWriteFrames(ptr noundef, i32 noundef, ptr noundef, i64 noundef) local_unnamed_addr #1

; Function Attrs: mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite)
declare void @free(ptr allocptr nocapture noundef) local_unnamed_addr #3

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i64 @llvm.smin.i64(i64, i64) #4

; Function Attrs: nofree nounwind
declare noundef i64 @fwrite(ptr nocapture noundef, i64 noundef, i64 noundef, ptr nocapture noundef) local_unnamed_addr #5

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { mustprogress nofree nounwind willreturn allockind("alloc,uninitialized") allocsize(0) memory(inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { mustprogress nounwind willreturn allockind("free") memory(argmem: readwrite, inaccessiblemem: readwrite) "alloc-family"="malloc" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #5 = { nofree nounwind }
attributes #6 = { nounwind }
attributes #7 = { nounwind allocsize(0) }
attributes #8 = { cold }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !6, i64 0}
!6 = !{!"any pointer", !7, i64 0}
!7 = !{!"omnipotent char", !8, i64 0}
!8 = !{!"Simple C/C++ TBAA"}
