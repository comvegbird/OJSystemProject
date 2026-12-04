package com.oj.controller;

import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.service.AuthService;
import com.oj.service.SubmissionService.SubmissionRateLimitException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;

@RestControllerAdvice
public class GlobalExceptionHandler {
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

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiResponse<Void>> handleOther(Exception e) {
        e.printStackTrace();
        return ResponseEntity.internalServerError()
                .body(new ApiResponse<>(500, "服务器内部错误", null));
    }
}
