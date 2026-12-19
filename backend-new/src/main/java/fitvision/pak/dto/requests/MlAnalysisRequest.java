package fitvision.pak.dto.requests;

import fitvision.pak.model.Exercise;
import fitvision.pak.model.TrackedSide;
import fitvision.pak.model.ViewType;
import java.util.UUID;

public record MlAnalysisRequest(
    UUID analysisId,
    Exercise exercise,
    ViewType view,
    TrackedSide trackedSide,
    String videoUrl
) {}
