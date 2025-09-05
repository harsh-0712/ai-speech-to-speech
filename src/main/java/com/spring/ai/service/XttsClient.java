package com.spring.ai.service;

import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.reactive.function.BodyInserters;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

@Service
public class XttsClient {

    private final WebClient http;

    public XttsClient(WebClient.Builder b) {
        this.http = b.baseUrl("http://localhost:7003").build();
    }

    public Mono<byte[]> synthesize(String text, String language) {
        MultiValueMap<String, Object> form = new LinkedMultiValueMap<>();
        form.add("text", text);
        form.add("language", language);
        // fixed voice is preloaded server-side → no file param needed
        return http.post().uri("/tts")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(BodyInserters.fromMultipartData(form))
                .retrieve().bodyToMono(byte[].class);
    }
}
