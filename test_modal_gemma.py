import modal
import json

def test_gemma():
    print("Connecting to Modal app 'sim-inference-gemma'...")
    try:
        f = modal.Function.from_name("sim-inference-gemma", "generate")
    except Exception as e:
        print(f"Failed to lookup function: {e}")
        return

    system_prompt = "You are a helpful assistant. Output valid JSON."
    user_prompt = "Generate a JSON object with a 'message' field saying 'Hello from Gemma'."

    print("Sending request...")
    try:
        response = f.remote(system_prompt, user_prompt)
        print(f"Response received:\n{response}")
    except Exception as e:
        print(f"Inference failed: {e}")

if __name__ == "__main__":
    test_gemma()
