# pyright: reportAttributeAccessIssue=false
import openai
import numpy as np
import tempfile
import soundfile as sf
import os

# Ensure the recordings directory exists
os.makedirs('recordings', exist_ok=True)

# Ensure recordings/transcript.txt exists (create empty file if not)
transcript_path = 'recordings/transcript.txt'
if not os.path.exists(transcript_path):
    with open(transcript_path, 'w', encoding='utf-8') as f:
        pass  # Create an empty file


def transcribe_audio_numpy(audio_np: np.ndarray, samplerate=16000, model_name='whisper-1'):
    """
    Transcribes a NumPy audio array using OpenAI Whisper API and returns the transcribed text.
    Args:
        audio_np (np.ndarray): Audio data as a NumPy array (float32, mono)
        samplerate (int): Sample rate of the audio (default 16000)
        model_name (str): OpenAI Whisper model to use (default 'whisper-1')
    Returns:
        str: Transcribed text
    """
    openai.api_key = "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"
    try:
        # Save the NumPy array to a temporary WAV file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmpfile:
            sf.write(tmpfile.name, audio_np, samplerate)
            tmpfile_path = tmpfile.name

        with open(tmpfile_path, "rb") as audio_file:
            transcript = openai.Audio.transcribe(
                model=model_name,
                file=audio_file
            )
        os.unlink(tmpfile_path)
        return transcript["text"]
    except Exception as e:
        print(f"Transcription error: {e}")
        return ""

def append_transcript(text, filename=None):
    if filename is None:
        filename = os.path.join(os.path.dirname(__file__), "transcript.txt")
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(text.strip() + '\n')
    print(f"Transcript updated: {filename}")

def transcribe_with_speaker_mapping(
    meeting_audio_np,  # np.ndarray: meeting audio as numpy array
    reference_samples_np,  # dict: {speaker_name: reference_audio_np}
    huggingface_token,
    whisper_model_name='base',
    transcript_path='transcript.txt',
    samplerate=16000,
):
    """
    Transcribe a meeting audio (in-memory) with speaker diarization and speaker name mapping.
    Args:
        meeting_audio_np (np.ndarray): Meeting audio as numpy array (float32, mono)
        reference_samples_np (dict): {speaker_name: reference_audio_np}
        huggingface_token (str): HuggingFace token for pyannote models
        whisper_model_name (str): Whisper model to use
        transcript_path (str): Path to save the transcript
        samplerate (int): Sample rate of the audio (default 16000)
    Returns:
        str: Speaker-attributed transcript
    """
    import tempfile
    import soundfile as sf
    # 1. Write meeting audio to a temp file (RAM only, auto-deleted)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=True) as meeting_tmpfile:
        sf.write(meeting_tmpfile.name, meeting_audio_np, samplerate)
        meeting_wav_path = meeting_tmpfile.name

        # 2. Write reference audios to temp files
        ref_tmpfiles = {}
        for name, audio_np in reference_samples_np.items():
            tmpfile = tempfile.NamedTemporaryFile(suffix='.wav', delete=True)
            sf.write(tmpfile.name, audio_np, samplerate)
            ref_tmpfiles[name] = tmpfile

        try:
            # 3. Diarize
            diarization_pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization", use_auth_token=huggingface_token)
            diarization = diarization_pipeline(meeting_wav_path)

            # 4. Transcribe with Whisper (word-level timestamps)
            whisper_model = whisper.load_model(whisper_model_name)
            result = whisper_model.transcribe(meeting_wav_path, word_timestamps=True)
            words = []
            for segment in result['segments']:
                for word in segment.get('words', []):
                    if isinstance(word, dict):
                        word_dict: Dict[str, Any] = word  # type: ignore
                        start = word_dict.get('start', 0.0)
                        end = word_dict.get('end', 0.0)
                        text = word_dict.get('word', "")
                        words.append({
                            "start": start,
                            "end": end,
                            "text": text
                        })

            # 5. Speaker embedding model
            embedding_model = Model.from_pretrained("pyannote/embedding", use_auth_token=huggingface_token)

            def extract_embedding(audio_file, segment):
                waveform, sample_rate = embedding_model.audio.crop(audio_file, segment)
                with torch.no_grad():
                    emb = embedding_model(waveform[None])
                return emb.squeeze().cpu().numpy()

            # 6. Reference speaker embeddings
            reference_embeddings = {}
            for name, tmpfile in ref_tmpfiles.items():
                emb = extract_embedding(tmpfile.name, None)
                reference_embeddings[name] = emb

            def match_speaker(embedding, reference_embeddings):
                names = list(reference_embeddings.keys())
                refs = np.stack([reference_embeddings[name] for name in names])
                distances = cdist([embedding], refs, metric='cosine')[0]
                best_idx = np.argmin(distances)
                return names[best_idx], 1 - distances[best_idx]

            # 7. Assign speaker names to diarized segments
            speaker_segments = []
            for turn, _, _ in diarization.itertracks(yield_label=True):
                emb = extract_embedding(meeting_wav_path, turn)
                name, score = match_speaker(emb, reference_embeddings)
                speaker_segments.append({
                    "start": turn.start,
                    "end": turn.end,
                    "speaker": name
                })

            # 8. Align words to speakers
            def find_speaker_for_time(time, speaker_segments):
                for seg in speaker_segments:
                    if seg["start"] <= time < seg["end"]:
                        return seg["speaker"]
                return "Unknown"

            # 9. Build speaker-attributed transcript
            transcript = ""
            current_speaker = None
            for word in words:
                speaker = find_speaker_for_time(word["start"], speaker_segments)
                if speaker != current_speaker:
                    transcript += f"\n[{speaker}]: "
                    current_speaker = speaker
                transcript += word["text"] + " "

            # 10. Save transcript
            with open(transcript_path, "w", encoding="utf-8") as f:
                f.write(transcript.strip() + "\n")

            return transcript.strip()
        finally:
            # Clean up reference temp files
            for tmpfile in ref_tmpfiles.values():
                tmpfile.close()

# Example usage:
# from audio_record import record_vbcable_audio
# audio = record_vbcable_audio()
# print(transcribe_audio_numpy(audio)) 
# append_transcript("This is a transcribed sentence.")
# append_transcript("Another line.")
# with open('transcript.txt') as f: print(f.read()) 