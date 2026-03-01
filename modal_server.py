import modal
import os

# Strictly using the requested 27B model
MODEL_NAME = "mlabonne/gemma-3-27b-it-abliterated"

# Using a FRESH volume to ensure no old configs (like gemma-2-9b) interfere
volume = modal.Volume.from_name("sim-model-cache-v3", create_if_missing=True)

image = (
    modal.Image.debian_slim()
    .pip_install("vllm", "huggingface_hub", "hf_transfer")
    .env({
        "HF_HUB_ENABLE_HF_TRANSFER": "1",
        "PYTHONUNBUFFERED": "1"
    })
)

app = modal.App("sim-inference-gemma-v3")

@app.cls(
    gpu="A100:2", 
    image=image,
    timeout=1200, 
    volumes={"/root/.cache/huggingface": volume},
    secrets=[modal.Secret.from_name("huggingface-secret")]
)
class GemmaModel:
    @modal.enter()
    def load_model(self):
        # Ensure HF_TOKEN is in environment for vLLM
        print(f"DEBUG: HF_TOKEN present: {bool(os.environ.get('HF_TOKEN'))}")
        print(f"Starting model load for {MODEL_NAME} (27B) on 2 GPUs...")
        from vllm import LLM
        
        self.llm = LLM(
            model=MODEL_NAME,
            trust_remote_code=True,
            tensor_parallel_size=2,
            gpu_memory_utilization=0.90,
            max_model_len=4096 
        )
        print("Model loaded successfully.")
        
    @modal.method()
    def generate(self, system_prompt: str, user_prompt: str):
        from vllm import SamplingParams
        
        # Standard Gemma 3 / IT format
        full_prompt = f"<start_of_turn>user\n{system_prompt}\n\n{user_prompt}<end_of_turn>\n<start_of_turn>model\n"
        
        sampling_params = SamplingParams(
            temperature=0.7,
            top_p=0.9,
            max_tokens=512,
            stop=["<end_of_turn>", "<|endoftext|>", "<|file_separator|>"]
        )
        
        outputs = self.llm.generate([full_prompt], sampling_params)
        generated_text = outputs[0].outputs[0].text
        return generated_text.strip()

@app.function(
    gpu="A100:2", 
    image=image, 
    timeout=1800,
    volumes={"/root/.cache/huggingface": volume},
    secrets=[modal.Secret.from_name("huggingface-secret")]
)
def warmup():
    print(f"--- WARMUP START: {MODEL_NAME} ---")
    from vllm import LLM
    # This will trigger the download into the NEW volume
    LLM(
        model=MODEL_NAME,
        trust_remote_code=True,
        tensor_parallel_size=2,
        gpu_memory_utilization=0.90,
        max_model_len=4096 
    )
    print("--- WARMUP COMPLETE ---")
    return True

@app.function(secrets=[modal.Secret.from_name("huggingface-secret")])
def generate(system_prompt: str, user_prompt: str, model_name: str = "ignored"):
    model = GemmaModel()
    return model.generate.remote(system_prompt, user_prompt)