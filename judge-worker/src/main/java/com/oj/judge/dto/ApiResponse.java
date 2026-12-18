package com.oj.judge.dto;

public record ApiResponse<T>(int code, String message, T data) {
}
