; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.rndis_set_msg_type = type { i32, i32, i32, i32, i32, i32 }
%struct.rndis_set_cmplt_type = type { i32, i32, i32, i32 }

@llvm.compiler.used = appending global [1 x ptr] [ptr @rndis_set_response], section "llvm.metadata"

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @rndis_set_response(ptr noundef %0, ptr noundef %1, i32 noundef %2) #0 {
  %4 = alloca i32, align 4
  %5 = alloca ptr, align 8
  %6 = alloca ptr, align 8
  %7 = alloca i32, align 4
  %8 = alloca ptr, align 8
  %9 = alloca i32, align 4
  %10 = alloca i32, align 4
  %11 = alloca i32, align 4
  store ptr %0, ptr %5, align 8
  store ptr %1, ptr %6, align 8
  store i32 %2, ptr %7, align 4
  %12 = load ptr, ptr %5, align 8
  %13 = call ptr @rndis_queue_response(ptr noundef %12, i32 noundef 16)
  store ptr %13, ptr %8, align 8
  %14 = load ptr, ptr %8, align 8
  %15 = icmp ne ptr %14, null
  br i1 %15, label %17, label %16

16:                                               ; preds = %3
  store i32 -1, ptr %4, align 4
  br label %74

17:                                               ; preds = %3
  %18 = load ptr, ptr %6, align 8
  %19 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %18, i32 0, i32 5
  %20 = load i32, ptr %19, align 4
  %21 = call i32 @le32_to_cpu(i32 noundef %20)
  %22 = add i32 %21, 8
  store i32 %22, ptr %9, align 4
  %23 = load ptr, ptr %6, align 8
  %24 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %23, i32 0, i32 4
  %25 = load i32, ptr %24, align 4
  %26 = call i32 @le32_to_cpu(i32 noundef %25)
  store i32 %26, ptr %10, align 4
  %27 = load i32, ptr %10, align 4
  %28 = load i32, ptr %7, align 4
  %29 = icmp ugt i32 %27, %28
  br i1 %29, label %40, label %30

30:                                               ; preds = %17
  %31 = load i32, ptr %9, align 4
  %32 = load i32, ptr %7, align 4
  %33 = icmp uge i32 %31, %32
  br i1 %33, label %40, label %34

34:                                               ; preds = %30
  %35 = load i32, ptr %9, align 4
  %36 = load i32, ptr %10, align 4
  %37 = add i32 %35, %36
  %38 = load i32, ptr %7, align 4
  %39 = icmp ugt i32 %37, %38
  br i1 %39, label %40, label %41

40:                                               ; preds = %34, %30, %17
  store i32 -1, ptr %4, align 4
  br label %74

41:                                               ; preds = %34
  %42 = load ptr, ptr %5, align 8
  %43 = load ptr, ptr %6, align 8
  %44 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %43, i32 0, i32 3
  %45 = load i32, ptr %44, align 4
  %46 = call i32 @le32_to_cpu(i32 noundef %45)
  %47 = load i32, ptr %9, align 4
  %48 = load ptr, ptr %6, align 8
  %49 = zext i32 %47 to i64
  %50 = getelementptr inbounds i8, ptr %48, i64 %49
  %51 = load i32, ptr %10, align 4
  %52 = call i32 @ndis_set(ptr noundef %42, i32 noundef %46, ptr noundef %50, i32 noundef %51)
  store i32 %52, ptr %11, align 4
  %53 = call i32 @cpu_to_le32(i32 noundef -2147483646)
  %54 = load ptr, ptr %8, align 8
  %55 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %54, i32 0, i32 0
  store i32 %53, ptr %55, align 4
  %56 = load ptr, ptr %6, align 8
  %57 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %56, i32 0, i32 2
  %58 = load i32, ptr %57, align 4
  %59 = load ptr, ptr %8, align 8
  %60 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %59, i32 0, i32 2
  store i32 %58, ptr %60, align 4
  %61 = call i32 @cpu_to_le32(i32 noundef 16)
  %62 = load ptr, ptr %8, align 8
  %63 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %62, i32 0, i32 1
  store i32 %61, ptr %63, align 4
  %64 = load i32, ptr %11, align 4
  %65 = icmp slt i32 %64, 0
  br i1 %65, label %66, label %70

66:                                               ; preds = %41
  %67 = call i32 @cpu_to_le32(i32 noundef -1073741824)
  %68 = load ptr, ptr %8, align 8
  %69 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %68, i32 0, i32 3
  store i32 %67, ptr %69, align 4
  store i32 0, ptr %4, align 4
  br label %74

70:                                               ; preds = %41
  %71 = call i32 @cpu_to_le32(i32 noundef 0)
  %72 = load ptr, ptr %8, align 8
  %73 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %72, i32 0, i32 3
  store i32 %71, ptr %73, align 4
  store i32 0, ptr %4, align 4
  br label %74

74:                                               ; preds = %70, %66, %40, %16
  %75 = load i32, ptr %4, align 4
  ret i32 %75
}

declare ptr @rndis_queue_response(ptr noundef, i32 noundef) #1

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @le32_to_cpu(i32 noundef %0) #0 {
  %2 = alloca i32, align 4
  store i32 %0, ptr %2, align 4
  %3 = load i32, ptr %2, align 4
  ret i32 %3
}

declare i32 @ndis_set(ptr noundef, i32 noundef, ptr noundef, i32 noundef) #1

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @cpu_to_le32(i32 noundef %0) #0 {
  %2 = alloca i32, align 4
  store i32 %0, ptr %2, align 4
  %3 = load i32, ptr %2, align 4
  ret i32 %3
}

attributes #0 = { noinline nounwind optnone uwtable "frame-pointer"="all" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }

!llvm.module.flags = !{!0, !1, !2, !3, !4}
!llvm.ident = !{!5}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{i32 7, !"frame-pointer", i32 2}
!5 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
