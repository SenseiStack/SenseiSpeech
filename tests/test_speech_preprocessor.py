from senseispeech.processor import SpeechPreprocessor
import traceback

def test_processor():
    proc = SpeechPreprocessor()
    
    # 1. Test Normalization
    text = "The EHCP for Lucious. It cost $600."
    normalized = proc.normalize(text)
    print(f"DEBUG: Normalized -> '{normalized}'")
    
    if "E H C P" not in normalized:
        print(f"FAIL: 'E H C P' not in '{normalized}'")
    if "600 dollars" not in normalized:
        print(f"FAIL: '600 dollars' not in '{normalized}'")
    
    # 2. Test Chunking
    long_text = "Word word word word word word word word word word word word word word word word word word."
    chunks = proc.chunk(long_text, target_words=5)
    print(f"DEBUG: Chunks -> {chunks}")
    if len(chunks) <= 1:
        print(f"FAIL: Only {len(chunks)} chunks for long text")
    
    # 3. Test Jitter
    rate, vol = proc.apply_prosody_jitter(200, 1.0)
    print(f"DEBUG: Jitter -> {rate}, {vol:.2f}")

if __name__ == "__main__":
    try:
        test_processor()
        print("\nVerification complete.")
    except Exception:
        traceback.print_exc()
