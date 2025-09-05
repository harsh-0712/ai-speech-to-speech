package com.spring.ai.service;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.core.io.Resource;
import org.springframework.http.MediaType;
import org.springframework.web.reactive.function.BodyInserters;
import reactor.core.publisher.Mono;

import java.nio.file.Path;

@Service
public class AsrClient {
    private final WebClient http = WebClient.create("http://localhost:7001");

    public Mono<String> transcribe(Resource wavFile) {
        return http.post()
                .uri("/transcribe")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(BodyInserters.fromMultipartData("file", wavFile))
                .retrieve()
                .bodyToMono(String.class);
    }
}

