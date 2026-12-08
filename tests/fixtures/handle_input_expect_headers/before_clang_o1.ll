; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/before.c"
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

@H2O_URL_SCHEME_HTTPS = external constant %struct.st_h2o_url_scheme_t, align 8
@.str = private unnamed_addr constant [8 x i8] c"CONNECT\00", align 1
@.str.1 = private unnamed_addr constant [16 x i8] c"Invalid Request\00", align 1
@.str.2 = private unnamed_addr constant [25 x i8] c"Request Entity Too Large\00", align 1
@.str.3 = private unnamed_addr constant [28 x i8] c"request entity is too large\00", align 1
@.str.4 = private unnamed_addr constant [49 x i8] c"!h2o_linklist_is_linked(&stream->scheduler.link)\00", align 1
@.str.5 = private unnamed_addr constant [74 x i8] c"/home/jiang/dataset/vulnerability_objects/.staging/1001-a3lnbemx/before.c\00", align 1
@__PRETTY_FUNCTION__.handle_input_expect_headers = private unnamed_addr constant [121 x i8] c"int handle_input_expect_headers(struct st_h2o_http3_server_stream_t *, const uint8_t **, const uint8_t *, const char **)\00", align 1
@H2O_TOKEN_PRIORITY_token = external global %struct.st_h2o_token_t, align 4
@.str.6 = private unnamed_addr constant [41 x i8] c"CONNECT request cannot have request body\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @handle_input_expect_headers], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal i32 @handle_input_expect_headers(ptr noundef %0, ptr noundef %1, ptr noundef %2, ptr noundef %3) #0 {
  %5 = alloca %struct.st_h2o_http3_read_frame_t, align 8
  %6 = alloca i32, align 4
  %7 = alloca [16 x i8], align 16
  %8 = alloca i64, align 8
  %9 = tail call ptr @get_conn(ptr noundef %0) #4
  call void @llvm.lifetime.start.p0(i64 24, ptr nonnull %5) #4
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %6) #4
  store i32 0, ptr %6, align 4, !tbaa !5
  call void @llvm.lifetime.start.p0(i64 16, ptr nonnull %7) #4
  call void @llvm.lifetime.start.p0(i64 8, ptr nonnull %8) #4
  %10 = call i32 @h2o_http3_read_frame(ptr noundef nonnull %5, i32 noundef 0, i32 noundef 0, ptr noundef %1, ptr noundef %2, ptr noundef %3) #4
  %11 = icmp eq i32 %10, 0
  br i1 %11, label %12, label %102

12:                                               ; preds = %4
  %13 = load i64, ptr %5, align 8, !tbaa !9
  switch i64 %13, label %14 [
    i64 1, label %15
    i64 0, label %102
  ]

14:                                               ; preds = %12
  br label %102

15:                                               ; preds = %12
  store ptr @handle_input_expect_data, ptr %0, align 8, !tbaa !13
  %16 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1
  %17 = call ptr @get_conn(ptr noundef nonnull %0) #4
  %18 = load ptr, ptr %17, align 8, !tbaa !24
  %19 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 2
  %20 = load ptr, ptr %19, align 8, !tbaa !29
  %21 = load i64, ptr %20, align 8, !tbaa !30
  %22 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1
  %23 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 2
  %24 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 3
  %25 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 4
  %26 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 2
  %27 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 3
  %28 = getelementptr inbounds %struct.st_h2o_http3_read_frame_t, ptr %5, i64 0, i32 2
  %29 = load ptr, ptr %28, align 8, !tbaa !32
  %30 = getelementptr inbounds %struct.st_h2o_http3_read_frame_t, ptr %5, i64 0, i32 1
  %31 = load i64, ptr %30, align 8, !tbaa !33
  %32 = call i32 @h2o_qpack_parse_request(ptr noundef nonnull %16, ptr noundef %18, i64 noundef %21, ptr noundef nonnull %22, ptr noundef nonnull %23, ptr noundef nonnull %24, ptr noundef nonnull %25, ptr noundef nonnull %26, ptr noundef nonnull %6, ptr noundef nonnull %27, ptr noundef null, ptr noundef nonnull %7, ptr noundef nonnull %8, ptr noundef %29, i64 noundef %31, ptr noundef %3) #4
  switch i32 %32, label %102 [
    i32 3, label %33
    i32 0, label %33
  ]

33:                                               ; preds = %15, %15
  %34 = load i64, ptr %8, align 8, !tbaa !34
  %35 = icmp eq i64 %34, 0
  br i1 %35, label %37, label %36

36:                                               ; preds = %33
  call void @h2o_http3_send_qpack_header_ack(ptr noundef %9, ptr noundef nonnull %7, i64 noundef %34) #4
  br label %37

37:                                               ; preds = %36, %33
  %38 = load ptr, ptr %23, align 8, !tbaa !35
  %39 = icmp eq ptr %38, null
  br i1 %39, label %40, label %41

40:                                               ; preds = %37
  store ptr @H2O_URL_SCHEME_HTTPS, ptr %23, align 8, !tbaa !35
  br label %41

41:                                               ; preds = %40, %37
  %42 = load ptr, ptr %19, align 8, !tbaa !29
  %43 = load i64, ptr %42, align 8, !tbaa !30
  call void @h2o_probe_log_request(ptr noundef nonnull %16, i64 noundef %43) #4
  %44 = load ptr, ptr %22, align 8, !tbaa !36
  %45 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 1, i32 1, i32 0, i32 1
  %46 = load i64, ptr %45, align 8, !tbaa !37
  %47 = call i32 @h2o_memis(ptr noundef %44, i64 noundef %46, ptr noundef nonnull @.str, i64 noundef 7) #4
  %48 = icmp eq i32 %47, 0
  %49 = select i1 %48, i32 15, i32 5
  %50 = load i32, ptr %6, align 4, !tbaa !5
  %51 = icmp eq i32 %50, %49
  br i1 %51, label %53, label %52

52:                                               ; preds = %41
  call void @shutdown_stream(ptr noundef nonnull %0, i32 noundef 2, i32 noundef 2, i32 noundef 0) #4
  br label %102

53:                                               ; preds = %41
  %54 = icmp eq i32 %32, 3
  br i1 %54, label %55, label %58

55:                                               ; preds = %53
  %56 = load ptr, ptr %3, align 8, !tbaa !38
  %57 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 400, ptr noundef nonnull @.str.1, ptr noundef %56, ptr noundef nonnull %3) #4
  br label %102

58:                                               ; preds = %53
  %59 = load i64, ptr %27, align 8, !tbaa !39
  %60 = icmp eq i64 %59, -1
  br i1 %60, label %69, label %61

61:                                               ; preds = %58
  %62 = getelementptr inbounds %struct.st_h2o_http3_server_conn_t, ptr %9, i64 0, i32 1
  %63 = load ptr, ptr %62, align 8, !tbaa !40
  %64 = load ptr, ptr %63, align 8, !tbaa !41
  %65 = load i64, ptr %64, align 8, !tbaa !43
  %66 = icmp ugt i64 %59, %65
  br i1 %66, label %67, label %69

67:                                               ; preds = %61
  %68 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 413, ptr noundef nonnull @.str.2, ptr noundef nonnull @.str.3, ptr noundef %3) #4
  br label %102

69:                                               ; preds = %61, %58
  %70 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 3
  %71 = call i32 @h2o_linklist_is_linked(ptr noundef nonnull %70) #4
  %72 = icmp eq i32 %71, 0
  br i1 %72, label %74, label %73

73:                                               ; preds = %69
  call void @__assert_fail(ptr noundef nonnull @.str.4, ptr noundef nonnull @.str.5, i32 noundef 265, ptr noundef nonnull @__PRETTY_FUNCTION__.handle_input_expect_headers) #5
  unreachable

74:                                               ; preds = %69
  %75 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 4
  %76 = load i32, ptr %75, align 8, !tbaa !45
  %77 = icmp eq i32 %76, 0
  br i1 %77, label %78, label %89

78:                                               ; preds = %74
  %79 = call i64 @h2o_find_header(ptr noundef nonnull %26, ptr noundef nonnull @H2O_TOKEN_PRIORITY_token, i64 noundef -1) #4
  %80 = icmp eq i64 %79, -1
  br i1 %80, label %89, label %81

81:                                               ; preds = %78
  %82 = load ptr, ptr %26, align 8, !tbaa !46
  %83 = getelementptr inbounds %struct.anon.0, ptr %82, i64 %79, i32 1
  %84 = load ptr, ptr %83, align 8, !tbaa !47
  %85 = getelementptr inbounds %struct.anon.0, ptr %82, i64 %79, i32 1, i32 1
  %86 = load i64, ptr %85, align 8, !tbaa !48
  %87 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 3, i32 1
  %88 = call i32 @h2o_absprio_parse_priority(ptr noundef %84, i64 noundef %86, ptr noundef nonnull %87) #4
  br label %89

89:                                               ; preds = %78, %81, %74
  br i1 %48, label %101, label %90

90:                                               ; preds = %89
  %91 = load i64, ptr %27, align 8, !tbaa !39
  %92 = icmp eq i64 %91, -1
  br i1 %92, label %95, label %93

93:                                               ; preds = %90
  %94 = call i32 @handle_input_expect_headers_send_http_error(ptr noundef nonnull %0, i32 noundef 400, ptr noundef nonnull @.str.1, ptr noundef nonnull @.str.6, ptr noundef %3) #4
  br label %102

95:                                               ; preds = %90
  call void @set_state(ptr noundef nonnull %0, i32 noundef 0, i32 noundef 0) #4
  %96 = call ptr @h2o_mem_alloc(i64 noundef 32) #4
  %97 = getelementptr inbounds %struct.st_h2o_http3_server_stream_t, ptr %0, i64 0, i32 5
  store ptr %96, ptr %97, align 8, !tbaa !49
  store ptr null, ptr %96, align 8, !tbaa !50
  %98 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %96, i64 0, i32 1
  store ptr %0, ptr %98, align 8, !tbaa !54
  %99 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %96, i64 0, i32 2
  store i32 0, ptr %99, align 8, !tbaa !55
  %100 = getelementptr inbounds %struct.st_h2o_http3_tunnel_t, ptr %96, i64 0, i32 2, i32 1
  store ptr @tunnel_write_delayed, ptr %100, align 8, !tbaa.struct !56
  call void @h2o_process_request(ptr noundef nonnull %16) #4
  br label %102

101:                                              ; preds = %89
  call void @set_state(ptr noundef nonnull %0, i32 noundef 1, i32 noundef 0) #4
  br label %102

102:                                              ; preds = %52, %55, %67, %93, %95, %101, %15, %12, %4, %14
  %103 = phi i32 [ 0, %14 ], [ %10, %4 ], [ 1, %12 ], [ %32, %15 ], [ 0, %52 ], [ %57, %55 ], [ %68, %67 ], [ %94, %93 ], [ 0, %95 ], [ 0, %101 ]
  call void @llvm.lifetime.end.p0(i64 8, ptr nonnull %8) #4
  call void @llvm.lifetime.end.p0(i64 16, ptr nonnull %7) #4
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %6) #4
  call void @llvm.lifetime.end.p0(i64 24, ptr nonnull %5) #4
  ret i32 %103
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

declare ptr @get_conn(ptr noundef) local_unnamed_addr #2

declare i32 @h2o_http3_read_frame(ptr noundef, i32 noundef, i32 noundef, ptr noundef, ptr noundef, ptr noundef) local_unnamed_addr #2

declare i32 @handle_input_expect_data(ptr noundef, ptr noundef, ptr noundef, ptr noundef) #2

declare i32 @h2o_qpack_parse_request(ptr noundef, ptr noundef, i64 noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #2

declare void @h2o_http3_send_qpack_header_ack(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #2

declare void @h2o_probe_log_request(ptr noundef, i64 noundef) local_unnamed_addr #2

declare i32 @h2o_memis(ptr noundef, i64 noundef, ptr noundef, i64 noundef) local_unnamed_addr #2

declare void @shutdown_stream(ptr noundef, i32 noundef, i32 noundef, i32 noundef) local_unnamed_addr #2

declare i32 @handle_input_expect_headers_send_http_error(ptr noundef, i32 noundef, ptr noundef, ptr noundef, ptr noundef) local_unnamed_addr #2

declare i32 @h2o_linklist_is_linked(ptr noundef) local_unnamed_addr #2

; Function Attrs: noreturn nounwind
declare void @__assert_fail(ptr noundef, ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #3

declare i64 @h2o_find_header(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #2

declare i32 @h2o_absprio_parse_priority(ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #2

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

declare void @set_state(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #2

declare ptr @h2o_mem_alloc(i64 noundef) local_unnamed_addr #2

declare void @tunnel_write_delayed(ptr noundef) #2

declare void @h2o_process_request(ptr noundef) local_unnamed_addr #2

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { noreturn nounwind "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { nounwind }
attributes #5 = { noreturn nounwind }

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
