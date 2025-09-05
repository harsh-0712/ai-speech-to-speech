package com.spring.ai.controller;

import com.spring.ai.service.AsrClient;
import com.spring.ai.service.GrammarService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.*;
import org.springframework.http.codec.multipart.FilePart;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.nio.file.*;

@RestController
@RequiredArgsConstructor
@RequestMapping("/api/voice/old")
public class PipelineControllerOld {

    @Autowired
    private AsrClient asr;
    @Autowired
    private GrammarService grammar;

    @PostMapping(
            value = "/correct",
            consumes = MediaType.MULTIPART_FORM_DATA_VALUE,
            produces = MediaType.TEXT_PLAIN_VALUE
    )
    public Mono<String> correct(@RequestPart("audio") FilePart audio) {
        // create a temp file (offload filesystem work)
        Mono<Path> createTmp = Mono.fromCallable(() -> Files.createTempFile("in", ".wav"))
                .subscribeOn(Schedulers.boundedElastic());

        return createTmp.flatMap(tmp ->
                // save upload to disk (non-blocking)
                audio.transferTo(tmp)
                        .then(asr.transcribe(new FileSystemResource(tmp)))         // call ASR (non-blocking WebClient)
                        .flatMap(grammar::fixGrammar)       // call LLM (offloaded inside the service)
                        // cleanup the temp file (even on error)
                .flatMap(fixed ->
                        Mono.fromCallable(() -> {
                            Files.deleteIfExists(tmp);
                            return fixed;
                        }).subscribeOn(Schedulers.boundedElastic())
                )
        );
    }
}


