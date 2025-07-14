import sys
import subprocess
import time
from audio_record import record_vbcable_audio
from audio_transcribe import transcribe_audio_numpy, append_transcript, transcribe_with_speaker_mapping

# Provide your reference samples and HuggingFace token here
reference_samples = {
    "Alice": "alice.wav",
    "Bob": "bob.wav"
}
huggingface_token = "YOUR_HF_TOKEN"

MEETING_JOIN_SCRIPTS = {
    'meet': 'meeting_transcriber.py',
    'zoom': 'zoom_auto_join.py',
    'teams': 'teams_auto_join.py',
}

ONE_HOUR = 60 * 60

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python auto_transcribe_meeting.py [meet|zoom|teams] <meeting_link>")
        sys.exit(1)
    platform = sys.argv[1].lower()
    meeting_link = sys.argv[2]
    join_script = MEETING_JOIN_SCRIPTS.get(platform)
    if not join_script:
        print(f"Unknown platform: {platform}. Choose from: {list(MEETING_JOIN_SCRIPTS.keys())}")
        sys.exit(1)

    # Ensure transcript.txt is created/cleared at the start
    import os
    transcript_path = os.path.join(os.path.dirname(__file__), "transcript.txt")
    with open(transcript_path, 'w', encoding='utf-8') as f:
        f.write("")
    print(f"Transcript file created/cleared: {transcript_path}")

    proc = None
    audio_segments = []
    try:
        # Start the meeting join script as a subprocess
        try:
            proc = subprocess.Popen([sys.executable, join_script, meeting_link])
            print(f"Started meeting join script: {join_script}")
        except Exception as e:
            print(f"Failed to start meeting join script: {e}")
            sys.exit(1)

        start_time = time.time()
        while time.time() - start_time < ONE_HOUR:
            try:
                print("Recording 5 seconds of audio...")
                audio = record_vbcable_audio()
                audio_segments.append(audio)
            except Exception as e:
                print(f"Audio recording error: {e}")
                continue
            try:
                print("Transcribing...")
                text = transcribe_audio_numpy(audio)
                print("Transcription:", text)
                append_transcript(text, filename=transcript_path)
            except Exception as e:
                print(f"Transcription error: {e}")
                continue
    except KeyboardInterrupt:
        print("Interrupted by user.")
    finally:
        if proc is not None:
            proc.terminate()
            print("Meeting join script terminated.")

    print(f"Meeting finished. Transcript saved at: {transcript_path}")

    # After recording, save the full meeting audio for diarization/transcription
    try:
        import numpy as np
        import soundfile as sf
        if audio_segments:
            full_audio = np.concatenate(audio_segments)
            sf.write("meeting.wav", full_audio, 16000)
        else:
            print("No audio segments recorded. Skipping diarization and speaker mapping.")
            sys.exit(1)
    except Exception as e:
        print(f"Error saving meeting audio: {e}")
        sys.exit(1)

    # Call speaker-attributed transcription
    try:
        print("Running speaker-attributed transcription...")
        transcript = transcribe_with_speaker_mapping(
            meeting_wav="meeting.wav",
            reference_samples=reference_samples,
            huggingface_token=huggingface_token
        )
        print("Speaker-attributed transcript saved to transcript.txt")
    except Exception as e:
        print(f"Speaker-attributed transcription error: {e}")
        sys.exit(1) 