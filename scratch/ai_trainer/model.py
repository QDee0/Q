import json
import torch
import torch.nn as nn

class IntentModel(nn.Module):
    def __init__(self):
        super().__init__()
        # Input size: 128 (text features) + 3 (one-hot tone) = 131
        self.fc1 = nn.Linear(131, 64)
        self.fc2 = nn.Linear(64, 32)
        self.relu = nn.ReLU()
        self.command_head = nn.Linear(32, 10)
        self.template_head = nn.Linear(32, 15)

    def forward(self, x):
        x = self.relu(self.fc1(x))
        embedding = self.relu(self.fc2(x))
        return {
            "embedding": embedding,
            "command_logits": self.command_head(embedding),
            "template_logits": self.template_head(embedding),
        }

def export_to_json(model, filename):
    data = {}
    for name, module in model.named_modules():
        if isinstance(module, nn.Linear):
            data[name] = {
                "weight": module.weight.detach().cpu().tolist(),
                "bias": module.bias.detach().cpu().tolist(),
            }
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
