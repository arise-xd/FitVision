package fitvision.pak.dto.requests;

import java.util.List;

public record MlResultCallback(
    String status,
    Integer repetitionCount,
    List<RepetitionDto> repetitions,
    ErrorDto error
) {
    public record RepetitionDto(long startMs, long bottomMs, long endMs) {}
    public record ErrorDto(String code, String message) {}
}
