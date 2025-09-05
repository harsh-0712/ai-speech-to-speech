package com.spring.ai.service;

import org.springframework.ai.chat.client.ChatClient;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import lombok.RequiredArgsConstructor;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.util.Objects;

@Service
@RequiredArgsConstructor
public class GrammarService {

    @Autowired
    private ChatClient chatClient;

    public Mono<String> fixGrammar(String input) {
        return Mono.fromCallable(() ->
                        Objects.requireNonNull(chatClient
                                        .prompt()
                                        .system("""
                                                  You are a precise grammar corrector.
                                                  Return ONLY the corrected text; preserve meaning and tone.
                                                  If already correct, return unchanged.
                                                """)
                                        .user(input)
                                        .call()
                                        .content())
                                .trim()
                )
                .subscribeOn(Schedulers.boundedElastic()); // offload blocking to elastic pool
    }
}
