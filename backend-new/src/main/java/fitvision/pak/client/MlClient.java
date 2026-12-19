package fitvision.pak.client;

import fitvision.pak.dto.requests.MlAnalysisRequest;
import fitvision.pak.dto.response.MlAcceptedResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.web.client.RestClient;

@Component
public class MlClient {
    private final RestClient restClient;
    private final String token;

    public MlClient(@Value("${ml.api.url}") String mlApiUrl,
                    @Value("${ml.api.token}") String token) {
        this.restClient = RestClient.builder().baseUrl(mlApiUrl).build();
        this.token = token;
    }

    public MlAcceptedResponse sendForAnalysis(MlAnalysisRequest request) {
        return restClient.post()
            .uri("/internal/analyses")
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
            .body(request)
            .retrieve()
            .body(MlAcceptedResponse.class);
    }
}
