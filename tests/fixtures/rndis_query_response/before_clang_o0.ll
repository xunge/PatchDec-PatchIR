; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/1-ln862r_p/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/1-ln862r_p/before.c"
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
  %23 = load i32, ptr %10, align 4
  %24 = load i32, ptr %11, align 4
  %25 = add i32 %23, %24
  %26 = load i32, ptr %7, align 4
  %27 = icmp ugt i32 %25, %26
  br i1 %27, label %28, label %29

28:                                               ; preds = %3
  store i32 1, ptr %4, align 4
  br label %104

29:                                               ; preds = %3
  %30 = load ptr, ptr %5, align 8
  %31 = load ptr, ptr %6, align 8
  %32 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %31, i32 0, i32 3
  %33 = load i32, ptr %32, align 4
  %34 = call i32 @le32_to_cpu(i32 noundef %33)
  %35 = load i32, ptr %10, align 4
  %36 = load ptr, ptr %6, align 8
  %37 = zext i32 %35 to i64
  %38 = getelementptr inbounds i8, ptr %36, i64 %37
  %39 = load i32, ptr %11, align 4
  %40 = getelementptr inbounds [4 x i8], ptr %9, i64 0, i64 0
  %41 = call i32 @ndis_query(ptr noundef %30, i32 noundef %34, ptr noundef %38, i32 noundef %39, ptr noundef %40, i32 noundef 4)
  store i32 %41, ptr %12, align 4
  %42 = load i32, ptr %12, align 4
  %43 = icmp slt i32 %42, 0
  br i1 %43, label %44, label %45

44:                                               ; preds = %29
  br label %47

45:                                               ; preds = %29
  %46 = load i32, ptr %12, align 4
  br label %47

47:                                               ; preds = %45, %44
  %48 = phi i32 [ 0, %44 ], [ %46, %45 ]
  %49 = sext i32 %48 to i64
  %50 = add i64 24, %49
  %51 = trunc i64 %50 to i32
  store i32 %51, ptr %13, align 4
  %52 = load ptr, ptr %5, align 8
  %53 = load i32, ptr %13, align 4
  %54 = call ptr @rndis_queue_response(ptr noundef %52, i32 noundef %53)
  store ptr %54, ptr %8, align 8
  %55 = load ptr, ptr %8, align 8
  %56 = icmp ne ptr %55, null
  br i1 %56, label %58, label %57

57:                                               ; preds = %47
  store i32 1, ptr %4, align 4
  br label %104

58:                                               ; preds = %47
  %59 = call i32 @cpu_to_le32(i32 noundef -2147483646)
  %60 = load ptr, ptr %8, align 8
  %61 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %60, i32 0, i32 0
  store i32 %59, ptr %61, align 4
  %62 = load ptr, ptr %6, align 8
  %63 = getelementptr inbounds %struct.rndis_query_msg_type, ptr %62, i32 0, i32 2
  %64 = load i32, ptr %63, align 4
  %65 = load ptr, ptr %8, align 8
  %66 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %65, i32 0, i32 2
  store i32 %64, ptr %66, align 4
  %67 = load i32, ptr %13, align 4
  %68 = call i32 @cpu_to_le32(i32 noundef %67)
  %69 = load ptr, ptr %8, align 8
  %70 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %69, i32 0, i32 1
  store i32 %68, ptr %70, align 4
  %71 = load i32, ptr %12, align 4
  %72 = icmp slt i32 %71, 0
  br i1 %72, label %73, label %83

73:                                               ; preds = %58
  %74 = call i32 @cpu_to_le32(i32 noundef -1073741823)
  %75 = load ptr, ptr %8, align 8
  %76 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %75, i32 0, i32 3
  store i32 %74, ptr %76, align 4
  %77 = call i32 @cpu_to_le32(i32 noundef 0)
  %78 = load ptr, ptr %8, align 8
  %79 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %78, i32 0, i32 4
  store i32 %77, ptr %79, align 4
  %80 = call i32 @cpu_to_le32(i32 noundef 0)
  %81 = load ptr, ptr %8, align 8
  %82 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %81, i32 0, i32 5
  store i32 %80, ptr %82, align 4
  store i32 0, ptr %4, align 4
  br label %104

83:                                               ; preds = %58
  %84 = call i32 @cpu_to_le32(i32 noundef 0)
  %85 = load ptr, ptr %8, align 8
  %86 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %85, i32 0, i32 3
  store i32 %84, ptr %86, align 4
  %87 = load i32, ptr %12, align 4
  %88 = icmp ne i32 %87, 0
  %89 = zext i1 %88 to i64
  %90 = select i1 %88, i64 16, i64 0
  %91 = trunc i64 %90 to i32
  %92 = call i32 @cpu_to_le32(i32 noundef %91)
  %93 = load ptr, ptr %8, align 8
  %94 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %93, i32 0, i32 5
  store i32 %92, ptr %94, align 4
  %95 = load i32, ptr %12, align 4
  %96 = call i32 @cpu_to_le32(i32 noundef %95)
  %97 = load ptr, ptr %8, align 8
  %98 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %97, i32 0, i32 4
  store i32 %96, ptr %98, align 4
  %99 = load ptr, ptr %8, align 8
  %100 = getelementptr inbounds %struct.rndis_query_cmplt_type, ptr %99, i64 1
  %101 = getelementptr inbounds [4 x i8], ptr %9, i64 0, i64 0
  %102 = load i32, ptr %12, align 4
  %103 = sext i32 %102 to i64
  call void @llvm.memcpy.p0.p0.i64(ptr align 4 %100, ptr align 1 %101, i64 %103, i1 false)
  store i32 0, ptr %4, align 4
  br label %104

104:                                              ; preds = %83, %73, %57, %28
  %105 = load i32, ptr %4, align 4
  ret i32 %105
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
