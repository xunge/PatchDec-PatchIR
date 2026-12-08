; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.st_h2o_url_scheme_t = type { ptr }
%struct.st_h2o_token_t = type { i32 }
%struct.st_h2o_http3_read_frame_t = type { i64, i64, ptr }
%struct.st_h2o_http3_server_stream_t = type { %struct.anon, %struct.st_h2o_req_t, ptr, %struct.st_h2o_http3_scheduler_t, i32, ptr }
%struct.anon = type { ptr }
%struct.st_h2o_req_t = type { %struct.st_h2o_mem_pool_t, %struct.st_h2o_req_input_t, %struct.st_h2o_headers_t, i64 }
%struct.st_h2o_mem_pool_t = type { ptr }
%struct.st_h2o_req_input_t = type { %struct.st_h2o_iovec_t, %struct.st_h2o_iovec_t, ptr, %struct.st_h2o_iovec_t, %struct.st_h2o_iovec_t }
%struct.st_h2o_iovec_t = type { ptr, i64 }
%struct.st_h2o_headers_t = type { ptr, i64 }
%struct.st_h2o_http3_scheduler_t = type { %struct.st_h2o_linklist_t, %struct.st_h2o_absprio_t }
%struct.st_h2o_linklist_t = type { ptr, ptr }
%struct.st_h2o_absprio_t = type { i32, i32 }
%struct.st_h2o_http3_server_conn_t = type { %struct.st_h2o_h3_conn_t, %struct.st_h2o_context_super_t }
%struct.st_h2o_h3_conn_t = type { %struct.st_h2o_h3_qpack_t }
%struct.st_h2o_h3_qpack_t = type { ptr }
%struct.st_h2o_context_super_t = type { ptr }
%struct.anon.0 = type { %struct.st_h2o_iovec_t, %struct.st_h2o_iovec_t }
%struct.st_h2o_http3_tunnel_t = type { ptr, ptr, %struct.anon.1 }
%struct.anon.1 = type { i32, %struct.st_h2o_timer_t }
%struct.st_h2o_timer_t = type { ptr }

@.str = private unnamed_addr constant [14 x i8] c"!in_generator\00", align 1
@.str.1 = private unnamed_addr constant [73 x i8] c"/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/after.c\00", align 1
@__PRETTY_FUNCTION__.handle_input_expect_headers = private unnamed_addr constant [126 x i8] c"int handle_input_expect_headers(struct st_h2o_http3_server_stream_t *, const uint8_t **, const uint8_t *, int, const char **)\00", align 1
@H2O_URL_SCHEME_HTTPS = external constant %struct.st_h2o_url_scheme_t, align 8
@.str.2 = private unnamed_addr constant [8 x i8] c"CONNECT\00", align 1
@.str.3 = private unnamed_addr constant [16 x i8] c"Invalid Request\00", align 1
@.str.4 = private unnamed_addr constant [25 x i8] c"Request Entity Too Large\00", align 1
@.str.5 = private unnamed_addr constant [28 x i8] c"request entity is too large\00", align 1
@.str.6 = private unnamed_addr constant [49 x i8] c"!h2o_linklist_is_linked(&stream->scheduler.link)\00", align 1
@H2O_TOKEN_PRIORITY_token = external global %struct.st_h2o_token_t, align 4
@.str.7 = private unnamed_addr constant [41 x i8] c"CONNECT request cannot have request body\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @handle_input_expect_headers], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal i32 @handle_input_expect_headers(ptr noundef %0, ptr noundef %1, ptr noundef %2, i32 noundef %3, ptr noundef %4) #0 {
  %6 = alloca %struct.st_h2o_http3_read_frame_t, align 8
  %7 = alloca i32, align 4
  %8 = alloca [16 x i8], align 16
  %9 = alloca i64, align 8
  %10 = icmp eq i32 %3, 0
  br i1 %10, label %12, label %11

11:                                               ; preds = %5
  tail call void @__assert_fail(ptr noundef nonnull @.str, ptr noundef nonnull @.str.1, i32 noundef 208, ptr noundef nonnull @__PRETTY_FUNCTION__.handle_input_expect_headers) #4
  unreachable

12:                                               ; preds = %5
  %13 = tail call ptr @get_conn(ptr noundef %0) #5
  call void @llvm.lifetime.start.p0(i64 24, ptr nonnull %6) #5
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %7) #5
  store i32 0, ptr %7, align 4, !tbaa !5
  call void @llvm.lifetime.start.p0(i64 16, ptr nonnull %8) #5
  call void @llvm.lifetime.start.p0(i64 8, ptr nonnull %9) #5
  %14 = call i32 @h2o_http3_read_frame(ptr noundef nonnull %6, i32 noundef 0, i32 noundef 0, ptr noundef %1, ptr noundef %2, ptr noundef %4) #5
  %15 = icmp eq i32 %14, 0
  br i1 %15, label %16, label %106

16:                                               ; preds = %12
  %17 = load i64, ptr %6, align 8, !tbaa !9
  switch i64 %17, label %18 [
    i64 1, label %19
    i64 0, label %106
  ]

18:                                               ; preds = %16
  br label %106

19:                                               ; preds = %16
  store ptr @handle_input_expect_data, ptr %0, align 8, !tbaa !13
  %20 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1
  %21 = call ptr @get_conn(ptr noundef nonnull %0) #5
  %22 = load ptr, ptr %21, align 8, !tbaa !24
  %23 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 2
  %24 = load ptr, ptr %23, align 8, !tbaa !29
  %25 = load i64, ptr %24, align 8, !tbaa !30
  %26 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1
  %27 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 2
  %28 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 3
  %29 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 4
  %30 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 2
  %31 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 3
  %32 = getelementptr inbounds %struct.st_h2o_http3_read_frame_t, ptr %6, i64 0, i32 2
  %33 = load ptr, ptr %32, align 8, !tbaa !32
  %34 = getelementptr inbounds %struct.st_h2o_http3_read_frame_t, ptr %6, i64 0, i32 1
  %35 = load i64, ptr %34, align 8, !tbaa !33
  %36 = call i32 @h2o_qpack_parse_request(ptr noundef nonnull %20, ptr noundef %22, i64 noundef %25, ptr noundef nonnull %26, ptr noundef nonnull %27, ptr noundef nonnull %28, ptr noundef nonnull %29, ptr noundef nonnull %30, ptr noundef nonnull %7, ptr noundef nonnull %31, ptr noundef null, ptr noundef nonnull %8, ptr noundef nonnull %9, ptr noundef %33, i64 noundef %35, ptr noundef %4) #5
  switch i32 %36, label %106 [
    i32 3, label %37
    i32 0, label %37
  ]

37:                                               ; preds = %19, %19
  %38 = load i64, ptr %9, align 8, !tbaa !34
  %39 = icmp eq i64 %38, 0
  br i1 %39, label %41, label %40

40:                                               ; preds = %37
  call void @h2o_http3_send_qpack_header_ack(ptr noundef %13, ptr noundef nonnull %8, i64 noundef %38) #5
  br label %41

41:                                               ; preds = %40, %37
  %42 = load ptr, ptr %27, align 8, !tbaa !35
  %43 = icmp eq ptr %42, null
  br i1 %43, label %44, label %45

44:                                               ; preds = %41
  store ptr @H2O_URL_SCHEME_HTTPS, ptr %27, align 8, !tbaa !35
  br label %45

45:                                               ; preds = %44, %41
  %46 = load ptr, ptr %23, align 8, !tbaa !29
  %47 = load i64, ptr %46, align 8, !tbaa !30
  call void @h2o_probe_log_request(ptr noundef nonnull %20, i64 noundef %47) #5
  %48 = load ptr, ptr %26, align 8, !tbaa !36
  %49 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 0, i32 1
  %50 = load i64, ptr %49, align 8, !tbaa !37
  %51 = call i32 @h2o_memis(ptr noundef %48, i64 noundef %50, ptr noundef nonnull @.str.2, i64 noundef 7) #5
  %52 = icmp eq i32 %51, 0
  %53 = select i1 %52, i32 15, i32 5
  %54 = load i32, ptr %7, align 4, !tbaa !5
  %55 = icmp eq i32 %54, %53
  br i1 %55, label %57, label %56

56:                                               ; preds = %45
  call void @shutdown_stream(ptr noundef nonnull %0, i32 noundef 2, i32 noundef 2, i32 noundef 0) #5
  br label %106

57:                                               ; preds = %45
  %58 = icmp eq i32 %36, 3
  br i1 %58, label %59, label %62

59:                                               ; preds = %57
  %60 = load ptr, ptr %4, align 8, !tbaa !38
  %61 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 400, ptr noundef nonnull @.str.3, ptr noundef %60, ptr noundef nonnull %4) #5
  br label %106

62:                                               ; preds = %57
  %63 = load i64, ptr %31, align 8, !tbaa !39
  %64 = icmp eq i64 %63, -1
  br i1 %64, label %73, label %65

65:                                               ; preds = %62
  %66 = getelementptr inbounds %struct.st_h2o_http3_server_conn_t, ptr %13, i64 0, i32 1
  %67 = load ptr, ptr %66, align 8, !tbaa !40
  %68 = load ptr, ptr %67, align 8, !tbaa !41
  %69 = load i64, ptr %68, align 8, !tbaa !43
  %70 = icmp ugt i64 %63, %69
  br i1 %70, label %71, label %73

71:                                               ; preds = %65
  %72 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 413, ptr noundef nonnull @.str.4, ptr noundef nonnull @.str.5, ptr noundef %4) #5
  br label %106

73:                                               ; preds = %65, %62
  %74 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 3
  %75 = call i32 @h2o_linklist_is_linked(ptr noundef nonnull %74) #5
  %76 = icmp eq i32 %75, 0
  br i1 %76, label %78, label %77

77:                                               ; preds = %73
  call void @__assert_fail(ptr noundef nonnull @.str.6, ptr noundef nonnull @.str.1, i32 noundef 267, ptr noundef nonnull @__PRETTY_FUNCTION__.handle_input_expect_headers) #4
  unreachable

78:                                               ; preds = %73
  %79 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 4
  %80 = load i32, ptr %79, align 8, !tbaa !45
  %81 = icmp eq i32 %80, 0
  br i1 %81, label %82, label %93

82:                                               ; preds = %78
  %83 = call i64 @h2o_find_header(ptr noundef nonnull %30, ptr noundef nonnull @H2O_TOKEN_PRIORITY_token, i64 noundef -1) #5
  %84 = icmp eq i64 %83, -1
  br i1 %84, label %93, label %85

85:                                               ; preds = %82
  %86 = load ptr, ptr %30, align 8, !tbaa !46
  %87 = getelementptr inbounds %struct.anon.0, ptr %86, i64 %83, i32 1
  %88 = load ptr, ptr %87, align 8, !tbaa !47
  %89 = getelementptr inbounds %struct.anon.0, ptr %86, i64 %83, i32 1, i32 1
  %90 = load i64, ptr %89, align 8, !tbaa !48
  %91 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 3, i32 1
  %92 = call i32 @h2o_absprio_parse_priority(ptr noundef %88, i64 noundef %90, ptr noundef nonnull %91) #5
  br label %93

93:                                               ; preds = %82, %85, %78
  br i1 %52, label %105, label %94

94:                                               ; preds = %93
  %95 = load i64, ptr %31, align 8, !tbaa !39
  %96 = icmp eq i64 %95, -1
  br i1 %96, label %99, label %97

97:                                               ; preds = %94
  %98 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 400, ptr noundef nonnull @.str.3, ptr noundef nonnull @.str.7, ptr noundef %4) #5
  br label %106

99:                                               ; preds = %94
  call void @set_state(ptr noundef nonnull %0, i32 noundef 0, i32 noundef 0) #5
  %100 = call ptr @h2o_mem_alloc(i64 noundef 32) #5
  %101 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 5
  store ptr %100, ptr %101, align 8, !tbaa !49
  store ptr null, ptr %100, align 8, !tbaa !50
  %102 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %100, i64 0, i32 1
  store ptr %0, ptr %102, align 8, !tbaa !54
  %103 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %100, i64 0, i32 2
  store i32 0, ptr %103, align 8, !tbaa !55
  %104 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %100, i64 0, i32 2, i32 1
  store ptr @tunnel_write_delayed, ptr %104, align 8, !tbaa.struct !56
  call void @h2o_process_request(ptr noundef nonnull %20) #5
  br label %106

105:                                              ; preds = %93
  call void @set_state(ptr noundef nonnull %0, i32 noundef 1, i32 noundef 0) #5
  br label %106

106:                                              ; preds = %56, %59, %71, %97, %99, %105, %19, %16, %12, %18
  %107 = phi i32 [ 0, %18 ], [ %14, %12 ], [ 1, %16 ], [ %36, %19 ], [ 0, %56 ], [ %61, %59 ], [ %72, %71 ], [ %98, %97 ], [ 0, %99 ], [ 0, %105 ]
  call void @llvm.lifetime.end.p0(i64 8, ptr nonnull %9) #5
  call void @llvm.lifetime.end.p0(i64 16, ptr nonnull %8) #5
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %7) #5
  call void @llvm.lifetime.end.p0(i64 24, ptr nonnull %6) #5
  ret i32 %107
}

; Function Attrs: noreturn nounwind
declare void @__assert_fail(ptr noundef, ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #1

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #2

declare ptr @get_conn(ptr noundef) local_unnamed_addr #3

declare i32 @h2o_http3_read_frame(ptr noundef, i32 noundef, i32 noundef, ptr noundef, ptr noundef, ptr noundef) local_unnamed_addr #3

declare i32 @handle_input_expect_data(ptr noundef, ptr noundef, ptr noundef, ptr noundef) #3

declare i32 @h2o_qpack_parse_request(ptr noundef, ptr noundef, i64 noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #3

declare void @h2o_http3_send_qpack_header_ack(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

declare void @h2o_probe_log_request(ptr noundef, i64 noundef) local_unnamed_addr #3

declare i32 @h2o_memis(ptr noundef, i64 noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

declare void @shutdown_stream(ptr noundef, i32 noundef, i32 noundef, i32 noundef) local_unnamed_addr #3

declare i32 @handle_input_expect_headers_send_http_error(ptr noundef, i32 noundef, ptr noundef, ptr noundef, ptr noundef) local_unnamed_addr #3

declare i32 @h2o_linklist_is_linked(ptr noundef) local_unnamed_addr #3

declare i64 @h2o_find_header(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

declare i32 @h2o_absprio_parse_priority(ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #3

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #2

declare void @set_state(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #3

declare ptr @h2o_mem_alloc(i64 noundef) local_unnamed_addr #3

declare void @tunnel_write_delayed(ptr noundef) #3

declare void @h2o_process_request(ptr noundef) local_unnamed_addr #3

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { noreturn nounwind "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #3 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { noreturn nounwind }
attributes #5 = { nounwind }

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
!9 = !{!10, !11, i64 0}
!10 = !{!"st_h2o_http3_read_frame_t", !11, i64 0, !11, i64 8, !12, i64 16}
!11 = !{!"long", !7, i64 0}
!12 = !{!"any pointer", !7, i64 0}
!13 = !{!14, !12, i64 0}
!14 = !{!"st_h2o_http3_server_stream_t", !15, i64 0, !16, i64 8, !12, i64 112, !21, i64 120, !6, i64 144, !12, i64 152}
!15 = !{!"", !12, i64 0}
!16 = !{!"st_h2o_req_t", !17, i64 0, !18, i64 8, !20, i64 80, !11, i64 96}
!17 = !{!"st_h2o_mem_pool_t", !12, i64 0}
!18 = !{!"st_h2o_req_input_t", !19, i64 0, !19, i64 16, !12, i64 32, !19, i64 40, !19, i64 56}
!19 = !{!"st_h2o_iovec_t", !12, i64 0, !11, i64 8}
!20 = !{!"st_h2o_headers_t", !12, i64 0, !11, i64 8}
!21 = !{!"st_h2o_http3_scheduler_t", !22, i64 0, !23, i64 16}
!22 = !{!"st_h2o_linklist_t", !12, i64 0, !12, i64 8}
!23 = !{!"st_h2o_absprio_t", !6, i64 0, !6, i64 4}
!24 = !{!25, !12, i64 0}
!25 = !{!"st_h2o_http3_server_conn_t", !26, i64 0, !28, i64 8}
!26 = !{!"st_h2o_h3_conn_t", !27, i64 0}
!27 = !{!"st_h2o_h3_qpack_t", !12, i64 0}
!28 = !{!"st_h2o_context_super_t", !12, i64 0}
!29 = !{!14, !12, i64 112}
!30 = !{!31, !11, i64 0}
!31 = !{!"st_h2o_quic_stream_t", !11, i64 0}
!32 = !{!10, !12, i64 16}
!33 = !{!10, !11, i64 8}
!34 = !{!11, !11, i64 0}
!35 = !{!14, !12, i64 48}
!36 = !{!14, !12, i64 16}
!37 = !{!14, !11, i64 24}
!38 = !{!12, !12, i64 0}
!39 = !{!14, !11, i64 104}
!40 = !{!25, !12, i64 8}
!41 = !{!42, !12, i64 0}
!42 = !{!"st_h2o_context_t", !12, i64 0}
!43 = !{!44, !11, i64 0}
!44 = !{!"st_h2o_globalconf_t", !11, i64 0}
!45 = !{!14, !6, i64 144}
!46 = !{!14, !12, i64 88}
!47 = !{!19, !12, i64 0}
!48 = !{!19, !11, i64 8}
!49 = !{!14, !12, i64 152}
!50 = !{!51, !12, i64 0}
!51 = !{!"st_h2o_http3_tunnel_t", !12, i64 0, !12, i64 8, !52, i64 16}
!52 = !{!"", !6, i64 0, !53, i64 8}
!53 = !{!"st_h2o_timer_t", !12, i64 0}
!54 = !{!51, !12, i64 8}
!55 = !{!51, !6, i64 16}
!56 = !{i64 0, i64 8, !38}
