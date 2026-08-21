import { useEffect, useRef, useState } from "react";
import {
  isSpeechSupported,
  pauseSpeaking,
  resumeSpeaking,
  speakText,
  stopSpeaking,
} from "../utils/speechUtils";

export default function VoicePlayer({
  text,
  language = "Hindi",
  label = "Listen Aloud",
  compact = false,
  onChunkChange = () => {},
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [rate, setRate] = useState(0.85); // Slightly slower by default for clear medical instruction
  const [supported, setSupported] = useState(true);

  const onChunkChangeRef = useRef(onChunkChange);
  useEffect(() => {
    onChunkChangeRef.current = onChunkChange;
  }, [onChunkChange]);

  useEffect(() => {
    setSupported(isSpeechSupported());
  }, []);

  // Stop speech ONLY if language or text changes, or on unmount
  useEffect(() => {
    return () => {
      stopSpeaking();
      setIsPlaying(false);
      setIsPaused(false);
      if (onChunkChangeRef.current) onChunkChangeRef.current(-1);
    };
  }, [text, language]);

  const handlePlay = () => {
    if (!text) return;

    if (isPaused) {
      resumeSpeaking();
      setIsPaused(false);
      setIsPlaying(true);
      return;
    }

    setIsPlaying(true);
    setIsPaused(false);

    speakText(text, language, {
      rate,
      onStart: () => {
        setIsPlaying(true);
        setIsPaused(false);
      },
      onChunkStart: (idx) => {
        if (onChunkChangeRef.current) onChunkChangeRef.current(idx);
      },
      onEnd: () => {
        setIsPlaying(false);
        setIsPaused(false);
        if (onChunkChangeRef.current) onChunkChangeRef.current(-1);
      },
      onPause: () => {
        setIsPaused(true);
      },
      onResume: () => {
        setIsPaused(false);
        setIsPlaying(true);
      },
      onError: () => {
        setIsPlaying(false);
        setIsPaused(false);
        if (onChunkChangeRef.current) onChunkChangeRef.current(-1);
      },
    });
  };

  const handlePause = () => {
    pauseSpeaking();
    setIsPaused(true);
  };

  const handleStop = () => {
    stopSpeaking();
    setIsPlaying(false);
    setIsPaused(false);
    onChunkChange(-1);
  };

  const handleRateChange = (newRate) => {
    setRate(newRate);
    if (isPlaying) {
      stopSpeaking();
      setIsPlaying(false);
      setIsPaused(false);
      // Restart with new rate
      setTimeout(() => {
        speakText(text, language, {
          rate: newRate,
          onStart: () => setIsPlaying(true),
          onEnd: () => setIsPlaying(false),
          onError: () => setIsPlaying(false),
        });
      }, 50);
    }
  };

  if (!supported) return null;

  if (compact) {
    return (
      <button
        className={`btn-voice-compact ${isPlaying ? "is-speaking" : ""}`}
        type="button"
        title={isPlaying ? "Stop listening" : `Listen in ${language}`}
        onClick={(e) => {
          e.stopPropagation();
          if (isPlaying) {
            handleStop();
          } else {
            handlePlay();
          }
        }}
      >
        <span>{isPlaying ? "⏹️" : "🔊"}</span>
        <span>{isPlaying ? "Stop" : "Listen"}</span>
      </button>
    );
  }

  return (
    <div className={`voice-player-bar ${isPlaying ? "is-active" : ""}`}>
      <div className="voice-player-left">
        <button
          className="btn-voice-main"
          type="button"
          onClick={isPlaying && !isPaused ? handlePause : handlePlay}
          title={isPlaying && !isPaused ? "Pause voice guidance" : `Play in ${language}`}
        >
          <span className="voice-icon-symbol">
            {isPlaying && !isPaused ? "⏸️" : "🔊"}
          </span>
          <span className="voice-btn-label">
            {isPlaying && !isPaused
              ? "Pause Audio"
              : isPaused
              ? "Resume Audio"
              : label}
          </span>
        </button>

        {(isPlaying || isPaused) && (
          <button
            className="btn-voice-stop"
            type="button"
            onClick={handleStop}
            title="Stop voice guidance"
          >
            ⏹️ Stop
          </button>
        )}

        {isPlaying && !isPaused && (
          <div className="soundwave-bar" title="Speaking...">
            <span className="wave-bar bar-1" />
            <span className="wave-bar bar-2" />
            <span className="wave-bar bar-3" />
            <span className="wave-bar bar-4" />
            <span className="wave-bar bar-5" />
          </div>
        )}
      </div>

      <div className="voice-player-speed">
        <span className="speed-label">Speed:</span>
        <button
          className={`speed-pill ${rate === 0.75 ? "active" : ""}`}
          type="button"
          onClick={() => handleRateChange(0.75)}
          title="Slow & clear for elderly patients"
        >
          0.75x (Slow)
        </button>
        <button
          className={`speed-pill ${rate === 0.85 || rate === 1.0 ? "active" : ""}`}
          type="button"
          onClick={() => handleRateChange(0.85)}
          title="Normal speaking speed"
        >
          1x (Normal)
        </button>
      </div>
    </div>
  );
}
