package fitvision.pak.dto.response;

import java.time.Instant;

public record VideoUrlResponse(String videoUrl, Instant expiresAt) {}
