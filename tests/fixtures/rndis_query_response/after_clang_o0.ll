; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/1-ln862r_p/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/1-ln862r_p/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.rndis_query_msg_type = type { i32, i32, i32, i32, i32, i32 }
%struct.rndis_query_cmplt_type = type { i32, i32, i32, i32, i32, i32 }

@llvm.compiler.used = appending global [1 x ptr] [ptr @rndis_query_response], section "llvm.metadata"

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @rndis_query_response(ptr noundef %0, ptr noundef %1, i32 noundef %2) #0 {
  %4 = alloca i32, align 4
  %5 = alloca ptr, align 8
  %6 = alloca ptr, align 8
  %7 = alloca i32, align 4
  %8 = alloca ptr, align 8
  %9 = alloca [4 x i8], align 1
  %10 = alloca i32, align 4
  %11 = alloca i32, align 4
  %12 = alloca i32, align 4
  %13 = alloca i32, align 4
  store ptr %0, ptr %5, align 8
  store ptr %1, ptr %6, align 8
  store i32 %2, ptr %7, align 4
  %14 = load ptr, ptr %6, align 8
  %15 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %14, i32 0, i32 5
  %16 = load i32, ptr %15, align 4
  %17 = call i32 @le32_to_cpu(i32 noundef %16)
  %18 = add i32 %17, 8
  store i32 %18, ptr %10, align 4
  %19 = load ptr, ptr %6, align 8
  %20 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %19, i32 0, i32 4
  %21 = load i32, ptr %20, align 4
  %22 = call i32 @le32_to_cpu(i32 noundef %21)
  store i32 %22, ptr %11, align 4
  %23 = load i32, ptr %11, align 4
  %24 = load i32, ptr %7, align 4
  %25 = icmp ugt i32 %23, %24
  br i1 %25, label %36, label %26

26:                                               ; preds = %3
  %27 = load i32, ptr %10, align 4
  %28 = load i32, ptr %7, align 4
  %29 = icmp uge i32 %27, %28
  br i1 %29, label %36, label %30

30:                                               ; preds = %26
  %31 = load i32, ptr %10, align 4
  %32 = load i32, ptr %11, align 4
  %33 = add i32 %31, %32
  %34 = load i32, ptr %7, align 4
  %35 = icmp ugt i32 %33, %34
  br i1 %35, label %36, label %37

36:                                               ; preds = %30, %26, %3
  store i32 1, ptr %4, align 4
  br label %112

37:                                               ; preds = %30
  %38 = load ptr, ptr %5, align 8
  %39 = load ptr, ptr %6, align 8
  %40 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %39, i32 0, i32 3
  %41 = load i32, ptr %40, align 4
  %42 = call i32 @le32_to_cpu(i32 noundef %41)
  %43 = load i32, ptr %10, align 4
  %44 = load ptr, ptr %6, align 8
  %45 = zext i32 %43 to i64
  %46 = getelementptr inbounds i8, ptr %44, i64 %45
  %47 = load i32, ptr %11, align 4
  %48 = getelementptr inbounds [4 x i8], ptr %9, i64 0, i64 0
  %49 = call i32 @ndis_query(ptr noundef %38, i32 noundef %42, ptr noundef %46, i32 noundef %47, ptr noundef %48, i32 noundef 4)
  store i32 %49, ptr %12, align 4
  %50 = load i32, ptr %12, align 4
  %51 = icmp slt i32 %50, 0
  br i1 %51, label %52, label %53

52:                                               ; preds = %37
  br label %55

53:                                               ; preds = %37
  %54 = load i32, ptr %12, align 4
  br label %55

55:                                               ; preds = %53, %52
  %56 = phi i32 [ 0, %52 ], [ %54, %53 ]
  %57 = sext i32 %56 to i64
  %58 = add i64 24, %57
  %59 = trunc i64 %58 to i32
  store i32 %59, ptr %13, align 4
  %60 = load ptr, ptr %5, align 8
  %61 = load i32, ptr %13, align 4
  %62 = call ptr @rndis_queue_response(ptr noundef %60, i32 noundef %61)
  store ptr %62, ptr %8, align 8
  %63 = load ptr, ptr %8, align 8
  %64 = icmp ne ptr %63, null
  br i1 %64, label %66, label %65

65:                                               ; preds = %55
  store i32 1, ptr %4, align 4
  br label %112

66:                                               ; preds = %55
  %67 = call i32 @cpu_to_le32(i32 noundef -2147483646)
  %68 = load ptr, ptr %8, align 8
  %69 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %68, i32 0, i32 0
  store i32 %67, ptr %69, align 4
  %70 = load ptr, ptr %6, align 8
  %71 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %70, i32 0, i32 2
  %72 = load i32, ptr %71, align 4
  %73 = load ptr, ptr %8, align 8
  %74 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %73, i32 0, i32 2
  store i32 %72, ptr %74, align 4
  %75 = load i32, ptr %13, align 4
  %76 = call i32 @cpu_to_le32(i32 noundef %75)
  %77 = load ptr, ptr %8, align 8
  %78 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %77, i32 0, i32 1
  store i32 %76, ptr %78, align 4
  %79 = load i32, ptr %12, align 4
  %80 = icmp slt i32 %79, 0
  br i1 %80, label %81, label %91

81:                                               ; preds = %66
  %82 = call i32 @cpu_to_le32(i32 noundef -1073741823)
  %83 = load ptr, ptr %8, align 8
  %84 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %83, i32 0, i32 3
  store i32 %82, ptr %84, align 4
  %85 = call i32 @cpu_to_le32(i32 noundef 0)
  %86 = load ptr, ptr %8, align 8
  %87 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %86, i32 0, i32 4
  store i32 %85, ptr %87, align 4
  %88 = call i32 @cpu_to_le32(i32 noundef 0)
  %89 = load ptr, ptr %8, align 8
  %90 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %89, i32 0, i32 5
  store i32 %88, ptr %90, align 4
  store i32 0, ptr %4, align 4
  br label %112

91:                                               ; preds = %66
  %92 = call i32 @cpu_to_le32(i32 noundef 0)
  %93 = load ptr, ptr %8, align 8
  %94 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %93, i32 0, i32 3
  store i32 %92, ptr %94, align 4
  %95 = load i32, ptr %12, align 4
  %96 = icmp ne i32 %95, 0
  %97 = zext i1 %96 to i64
  %98 = select i1 %96, i64 16, i64 0
  %99 = trunc i64 %98 to i32
  %100 = call i32 @cpu_to_le32(i32 noundef %99)
  %101 = load ptr, ptr %8, align 8
  %102 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %101, i32 0, i32 5
  store i32 %100, ptr %102, align 4
  %103 = load i32, ptr %12, align 4
  %104 = call i32 @cpu_to_le32(i32 noundef %103)
  %105 = load ptr, ptr %8, align 8
  %106 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %105, i32 0, i32 4
  store i32 %104, ptr %106, align 4
  %107 = load ptr, ptr %8, align 8
  %108 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %107, i64 1
  %109 = getelementptr inbounds [4 x i8], ptr %9, i64 0, i64 0
  %110 = load i32, ptr %12, align 4
  %111 = sext i32 %110 to i64
  call void @llvm.memcpy.p0.p0.i64(ptr align 4 %108, ptr align 1 %109, i64 %111, i1 false)
  store i32 0, ptr %4, align 4
  br label %112

112:                                              ; preds = %91, %81, %65, %36
  %113 = load i32, ptr %4, align 4
  ret i32 %113
}

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @le32_to_cpu(i32 noundef %0) #0 {
  %2 = alloca i32, align 4
  store i32 %0, ptr %2, align 4
  %3 = load i32, ptr %2, align 4
  ret i32 %3
}

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @ndis_query(ptr noundef %0, i32 noundef %1, ptr noundef %2, i32 noundef %3, ptr noundef %4, i32 noundef %5) #0 {
  %7 = alloca ptr, align 8
  %8 = alloca i32, align 4
  %9 = alloca ptr, align 8
  %10 = alloca i32, align 4
  %11 = alloca ptr, align 8
  %12 = alloca i32, align 4
  store ptr %0, ptr %7, align 8
  store i32 %1, ptr %8, align 4
  store ptr %2, ptr %9, align 8
  store i32 %3, ptr %10, align 4
  store ptr %4, ptr %11, align 8
  store i32 %5, ptr %12, align 4
  ret i32 0
}

; Function Attrs: noinline nounwind optnone uwtable
define internal ptr @rndis_queue_response(ptr noundef %0, i32 noundef %1) #0 {
  %3 = alloca ptr, align 8
  %4 = alloca i32, align 4
  store ptr %0, ptr %3, align 8
  store i32 %1, ptr %4, align 4
  ret ptr null
}

; Function Attrs: noinline nounwind optnone uwtable
define internal i32 @cpu_to_le32(i32 noundef %0) #0 {
  %2 = alloca i32, align 4
  store i32 %0, ptr %2, align 4
  %3 = load i32, ptr %2, align 4
  ret i32 %3
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: readwrite)
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg) #1

attributes #0 = { noinline nounwind optnone uwtable "frame-pointer"="all" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { nocallback nofree nounwind willreturn memory(argmem: readwrite) }

!llvm.module.flags = !{!0, !1, !2, !3, !4}
!llvm.ident = !{!5}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{i32 7, !"frame-pointer", i32 2}
!5 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
