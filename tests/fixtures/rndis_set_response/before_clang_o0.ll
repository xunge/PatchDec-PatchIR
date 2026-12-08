; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/2-ymbmesdo/before.c"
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
  br label %66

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
  %27 = load i32, ptr %9, align 4
  %28 = load i32, ptr %10, align 4
  %29 = add i32 %27, %28
  %30 = load i32, ptr %7, align 4
  %31 = icmp ugt i32 %29, %30
  br i1 %31, label %32, label %33

32:                                               ; preds = %17
  store i32 -1, ptr %4, align 4
  br label %66

33:                                               ; preds = %17
  %34 = load ptr, ptr %5, align 8
  %35 = load ptr, ptr %6, align 8
  %36 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %35, i32 0, i32 3
  %37 = load i32, ptr %36, align 4
  %38 = call i32 @le32_to_cpu(i32 noundef %37)
  %39 = load i32, ptr %9, align 4
  %40 = load ptr, ptr %6, align 8
  %41 = zext i32 %39 to i64
  %42 = getelementptr inbounds i8, ptr %40, i64 %41
  %43 = load i32, ptr %10, align 4
  %44 = call i32 @ndis_set(ptr noundef %34, i32 noundef %38, ptr noundef %42, i32 noundef %43)
  store i32 %44, ptr %11, align 4
  %45 = call i32 @cpu_to_le32(i32 noundef -2147483646)
  %46 = load ptr, ptr %8, align 8
  %47 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %46, i32 0, i32 0
  store i32 %45, ptr %47, align 4
  %48 = load ptr, ptr %6, align 8
  %49 = getelementptr inbounds %struct.rndis_set_msg_type, ptr %48, i32 0, i32 2
  %50 = load i32, ptr %49, align 4
  %51 = load ptr, ptr %8, align 8
  %52 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %51, i32 0, i32 2
  store i32 %50, ptr %52, align 4
  %53 = call i32 @cpu_to_le32(i32 noundef 16)
  %54 = load ptr, ptr %8, align 8
  %55 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %54, i32 0, i32 1
  store i32 %53, ptr %55, align 4
  %56 = load i32, ptr %11, align 4
  %57 = icmp slt i32 %56, 0
  br i1 %57, label %58, label %62

58:                                               ; preds = %33
  %59 = call i32 @cpu_to_le32(i32 noundef -1073741824)
  %60 = load ptr, ptr %8, align 8
  %61 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %60, i32 0, i32 3
  store i32 %59, ptr %61, align 4
  store i32 0, ptr %4, align 4
  br label %66

62:                                               ; preds = %33
  %63 = call i32 @cpu_to_le32(i32 noundef 0)
  %64 = load ptr, ptr %8, align 8
  %65 = getelementptr inbounds %struct.rndis_set_cmplt_type, ptr %64, i32 0, i32 3
  store i32 %63, ptr %65, align 4
  store i32 0, ptr %4, align 4
  br label %66

66:                                               ; preds = %62, %58, %32, %16
  %67 = load i32, ptr %4, align 4
  ret i32 %67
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
