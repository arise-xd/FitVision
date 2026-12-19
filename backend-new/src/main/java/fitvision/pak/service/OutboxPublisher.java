package fitvision.pak.service;

import org.springframework.amqp.rabbit.connection.CorrelationData;
import tools.jackson.databind.ObjectMapper;
import fitvision.pak.config.RabbitConfig;
import fitvision.pak.database.entity.OutboxMessage;
import fitvision.pak.database.repository.OutboxRepository;
import fitvision.pak.dto.AnalysisMessage;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.concurrent.TimeUnit;

@Service
public class OutboxPublisher {

    private final OutboxRepository outboxRepository;
    private final RabbitTemplate rabbitTemplate;
    private final ObjectMapper objectMapper;

    public OutboxPublisher(OutboxRepository outboxRepository,
                           RabbitTemplate rabbitTemplate,
                           ObjectMapper objectMapper) {
        this.outboxRepository = outboxRepository;
        this.rabbitTemplate = rabbitTemplate;
        this.objectMapper = objectMapper;
    }

    // turn on every 5 seconds
    @Scheduled(fixedDelay = 5000)
    @Transactional
    public void publishMessages() {
        List<OutboxMessage> pendingMessages = outboxRepository.findByStatus("PENDING");

        for (OutboxMessage message : pendingMessages) {
            try {
                AnalysisMessage analysisMessage = objectMapper.readValue(
                    message.getPayload(), AnalysisMessage.class);

                CorrelationData correlationData = new CorrelationData(message.getId().toString());

                rabbitTemplate.convertAndSend(
                    RabbitConfig.ANALYSIS_QUEUE,
                    analysisMessage,
                    correlationData
                );

                CorrelationData.Confirm confirm = correlationData.getFuture()
                    .get(5, TimeUnit.SECONDS);

                if (!confirm.ack()) {
                    throw new RuntimeException("Message NACKed by broker: " + confirm.reason());
                }

                if (correlationData.getReturned() != null) {
                    throw new RuntimeException("Message returned (unroutable): "
                        + correlationData.getReturned().getReplyText());
                }

                message.setStatus("SENT");
                outboxRepository.save(message);
                System.out.println("Message sent and confirmed: " + message.getId());

            } catch (Exception e) {
                System.err.println("Failed to send/confirm message " + message.getId()
                    + ". Will retry. Error: " + e.getMessage());
            }
        }
    }
}
