package fitvision.pak.api.analysis;

import fitvision.pak.database.services.AnalysisService;
import fitvision.pak.dto.requests.MlResultCallback;
import fitvision.pak.dto.response.VideoUrlResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.UUID;

@RestController
@RequestMapping("/internal/analyses")
public class MlCallbackController {

    private final AnalysisService analysisService;

    public MlCallbackController(AnalysisService analysisService) {
        this.analysisService = analysisService;
    }

    @PutMapping("/{id}/result")
    public ResponseEntity<Void> receiveResult(
        @PathVariable("id") UUID id,
        @RequestBody MlResultCallback callback) {

        analysisService.processMlCallback(id, callback);
        return ResponseEntity.noContent().build();
    }

//    @PutMapping("/{id}/fail")
//    public ResponseEntity<Void> receiveFailure(
//        @PathVariable("id") UUID id,
//        @RequestBody MlResultCallback callback) {
//        analysisService.markAsFailed(id, callback);
//        return ResponseEntity.noContent().build();
//    }

    @GetMapping("/{id}/video-url")
    public ResponseEntity<VideoUrlResponse> getFreshVideoUrl(@PathVariable("id") UUID id) {
        return ResponseEntity.ok(analysisService.getFreshVideoUrl(id));
    }
}
