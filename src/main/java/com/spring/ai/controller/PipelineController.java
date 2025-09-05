package com.spring.ai.controller;

import com.spring.ai.service.AsrClient;
import com.spring.ai.service.GrammarService;
import com.spring.ai.service.XttsClient;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.codec.multipart.FilePart;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.nio.file.Files;
import java.nio.file.Path;

@RestController
@RequiredArgsConstructor
@RequestMapping("/api/voice")
public class PipelineController {

    @Autowired
    private AsrClient asr;
    @Autowired
    private GrammarService grammar;
    @Autowired
    private XttsClient xttsClient;

    @PostMapping(
            value = "/correct",
            consumes = MediaType.MULTIPART_FORM_DATA_VALUE,
            produces = "audio/wav"
    )
    public Mono<ResponseEntity<byte[]>> correct(
            @RequestPart("audio") FilePart audio,
            @RequestParam(name = "language", defaultValue = "en") String language
    ) {
        Mono<Path> tmp = Mono.fromCallable(() -> Files.createTempFile("in", ".wav"))
                .subscribeOn(Schedulers.boundedElastic());

        return tmp.flatMap(path ->
                audio.transferTo(path)
                        .then(asr.transcribe(new FileSystemResource(path)))           // STT (non-blocking WebClient)
                        .flatMap(grammar::fixGrammar)          // Grammar (offloaded inside service)
                        .flatMap(text -> xttsClient.synthesize(text, language))
                        .flatMap(bytes ->
                                Mono.fromCallable(() -> {
                                    Files.deleteIfExists(path);
                                    return ResponseEntity.ok()
                                            .header("Content-Disposition","inline; filename=corrected.wav")
                                            .header("Content-Type","audio/wav")
                                            .body(bytes);
                                }).subscribeOn(Schedulers.boundedElastic())
                        )
                        .onErrorResume(ex ->
                                Mono.fromCallable(() -> { Files.deleteIfExists(path); return true; })
                                        .subscribeOn(Schedulers.boundedElastic())
                                        .then(Mono.error(ex))
                        )
        );
    }
}

