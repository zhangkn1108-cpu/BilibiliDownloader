import whisper

# Path to your audio file
audio_file = "audio.mp3"

# Load the Whisper model
# You can choose different models: "tiny", "base", "small", "medium", "large"
# "tiny" is fastest but least accurate, "large" is slowest but most accurate
# "turbo" is not a standard Whisper model name. I will assume "base" for a good balance.
model = whisper.load_model("base")

# Transcribe the audio
print(f"Transcribing {audio_file} using the base Whisper model...")
result = model.transcribe(audio_file)

# Print the transcription result
print("\nTranscription Complete:")
print(result["text"])
