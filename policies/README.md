# policies/

Every policy that was trained, per search arm, and the material of the LLM agents.

| Folder | Content |
|---|---|
| `B1_rastgele/`, `B1_rastgele_d2kb/` | Random-search policies (S1/S2 and S3) |
| `B2_tune/`, `B2_tune_d2k/`, `B2_tune_d2kb/`, `B2_tune_c4/` | Genetic-tuner policies and tuner states (S1, S2, S3, S4) |
| `H01_alt_ornek/` ... `H09_birlesim_d2k/` | Card-agent policies: down-/up-sampling, motion blur, vertical scale, haze, Gaussian blur, JPEG, scale, dose escalation, combination |
| `A3_llm/` | Feedback agent: prompt templates (`istem.md`, `istem_c4.md`), every prompt, raw response and policy per turn with SHA-256 fingerprints (S3 at top level, S4 in `c4/`) |
| `_ortak/` | Shared degradation plug-in applied to the training images |
| `k4_politikalar.json` | Registry of all policies |
