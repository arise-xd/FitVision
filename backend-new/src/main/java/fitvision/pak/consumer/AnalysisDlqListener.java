package fitvision.pak.consumer;

import fitvision.pak.config.RabbitConfig;
import fitvision.pak.database.services.AnalysisService;
import fitvision.pak.dto.AnalysisMessage;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

@Component
public class AnalysisDlqListener {

    private final AnalysisService analysisService;

    public AnalysisDlqListener(AnalysisService analysisService) {
        this.analysisService = analysisService;
    }

    @RabbitListener(queues = RabbitConfig.ANALYSIS_DLQ)
    public void handleDeadLetter(AnalysisMessage message) {
        analysisService.markFailedIfProcessing(
            message.analysisId(),
            "ML service unavailable after retries"
        );
    }
}
