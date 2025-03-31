from huggingface_hub import snapshot_download
from pathlib import Path

model_repo = input("enter the repo: ")
model_folder_repo = model_repo.split("/")[1]

print(model_repo)
print(model_folder_repo)

mistral_models_path = Path.cwd().joinpath('models', model_folder_repo)
mistral_models_path.mkdir(parents=True, exist_ok=True)

snapshot_download(
    repo_id=model_repo, 
    local_dir=mistral_models_path
)
