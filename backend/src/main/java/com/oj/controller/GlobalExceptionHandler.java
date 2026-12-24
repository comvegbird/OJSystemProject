package com.oj.controller;

import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.service.AuthService;
import com.oj.service.SubmissionService.SubmissionRateLimitException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.jdbc.CannotGetJdbcConnectionException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.multipart.support.MissingServletRequestPartException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.sql.SQLNonTransientConnectionException;
import java.sql.SQLTransientConnectionException;

@RestControllerAdvice
public class GlobalExceptionHandler {
    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(AuthService.ApiException.class)
    public ResponseEntity<ApiResponse<Void>> handleBiz(AuthService.ApiException e) {
        var response = ResponseEntity.status(e.getStatus());
        if (e instanceof SubmissionRateLimitException limit) {
            response.header(HttpHeaders.RETRY_AFTER, Long.toString(limit.getRetryAfterSeconds()));
        }
        return response.body(new ApiResponse<>(e.getStatus(), e.getMessage(), null));
    }

    @ExceptionHandler(org.springframework.security.access.AccessDeniedException.class)
    public ResponseEntity<ApiResponse<Void>> handleAccessDenied(Exception e) {
        return ResponseEntity.status(403).body(new ApiResponse<>(403, "无权执行该操作", null));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiResponse<Void>> handleValidation(MethodArgumentNotValidException e) {
        String message = e.getBindingResult().getFieldErrors().stream()
                .map(err -> err.getField() + ": " + err.getDefaultMessage())
                .findFirst().orElse("参数错误");
        return ResponseEntity.badRequest().body(new ApiResponse<>(400, message, null));
    }

    @ExceptionHandler({MethodArgumentTypeMismatchException.class, HttpMessageNotReadableException.class,
            MissingServletRequestParameterException.class, MissingServletRequestPartException.class})
    public ResponseEntity<ApiResponse<Void>> handleInvalidInput(Exception e) {
        return ResponseEntity.badRequest().body(new ApiResponse<>(400, "请求参数格式无效", null));
    }

    @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
    public ResponseEntity<ApiResponse<Void>> handleMethodNotAllowed(HttpRequestMethodNotSupportedException e) {
        return ResponseEntity.status(405).body(new ApiResponse<>(405, "不支持的请求方法", null));
    }

    @ExceptionHandler(MaxUploadSizeExceededException.class)
    public ResponseEntity<ApiResponse<Void>> handleMaxUploadSize(MaxUploadSizeExceededException e) {
        return ResponseEntity.status(413).body(new ApiResponse<>(413, "上传文件过大", null));
    }

    @ExceptionHandler(NoResourceFoundException.class)
    public ResponseEntity<ApiResponse<Void>> handleMissingResource(NoResourceFoundException e) {
        return ResponseEntity.status(404).body(new ApiResponse<>(404, "请求资源不存在", null));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiResponse<Void>> handleOther(Exception e) {
        for (Throwable cause = e; cause != null; cause = cause.getCause()) {
            if (cause instanceof CannotGetJdbcConnectionException || cause instanceof SQLTransientConnectionException
                    || cause instanceof SQLNonTransientConnectionException) {
                return ResponseEntity.status(503).body(new ApiResponse<>(503, "数据库暂时不可用，请稍后重试", null));
            }
        }
        log.error("Unhandled server exception", e);
        return ResponseEntity.internalServerError()
                .body(new ApiResponse<>(500, "服务器内部错误", null));
    }
}
