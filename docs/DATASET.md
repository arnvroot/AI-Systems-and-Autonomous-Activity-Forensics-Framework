# Dataset provenance

Source: [NVIDIA Nemotron-Agentic-v1 dataset card](https://huggingface.co/datasets/nvidia/Nemotron-Agentic-v1), `interactive_agent` split. The source dataset is attributed under CC BY 4.0; retain NVIDIA and dataset attribution when redistributing derived samples. Consult the dataset card and source repository for current license terms and citation requirements.

The downloader requests only a bounded train split (default 1,000, hard maximum 5,000). Raw rows go to `data/raw/`, which is gitignored. The preparation step preserves UUID, messages, tool definitions, license and `used_in`, and adds subset and transform version. It drops separate reasoning fields and removes message properties outside role/content/tool-call metadata. Public data is baseline agent behavior, not labeled as malicious. Import metadata records dataset name, subset, sample count, timestamp, transform version and license.

The local Ollama runtime is separate from this dataset. The default model tag is `qwen2.5:7b`; check the model publisher's license and applicable terms when pulling it.
