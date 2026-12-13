"""HHEM claim checker rebuilt from transformers' own T5 classes (no remote code).

The real HHEM-2.1-Open weights are not available in the test environment, so a tiny T5 with the same
layout (HHEM's `t5.` key prefix, a 2-label token-classification head, tied embeddings) is written to a
temporary bundle folder and loaded through the same code path the KB uses."""
from __future__ import annotations

import json

import pytest

torch = pytest.importorskip("torch", reason="torch not installed (models extra)")
transformers = pytest.importorskip("transformers", reason="transformers not installed (models extra)")
pytest.importorskip("safetensors", reason="safetensors not installed")


def _tiny_bundle(tmp_path, with_prompt=True, drop_embed=True):
    from safetensors.torch import save_file
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, T5Config, T5ForTokenClassification

    base = tmp_path / "hhem"
    flan, mdir = base / "flan-t5-base", base / "model"
    flan.mkdir(parents=True)
    mdir.mkdir(parents=True)
    words = ["<pad>", "</s>", "<unk>", "Determine", "if", "the", "hypothesis", "is", "true", "given",
             "premise?", "Premise:", "Hypothesis:", "Finance", "IT", "owns", "does", "not", "own",
             "Payments", "Gateway", "owned", "by", "since", "March", "2026."]
    tok = Tokenizer(models.WordLevel({w: i for i, w in enumerate(words)}, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    fast = PreTrainedTokenizerFast(tokenizer_object=tok, pad_token="<pad>", eos_token="</s>", unk_token="<unk>")
    fast.save_pretrained(str(flan))
    cfg = T5Config(vocab_size=len(words), d_model=16, d_kv=4, d_ff=32, num_layers=1, num_heads=2,
                   pad_token_id=0, eos_token_id=1, decoder_start_token_id=0)
    cfg.save_pretrained(str(flan))
    cfg.num_labels = 2
    torch.manual_seed(0)
    model = T5ForTokenClassification(cfg)
    state = {f"t5.{k}": v.clone().contiguous() for k, v in model.state_dict().items()}
    if drop_embed:
        state.pop("t5.transformer.encoder.embed_tokens.weight", None)
    save_file(state, str(mdir / "model.safetensors"))
    hcfg = {"model_type": "HHEMv2", "foundation": "google/flan-t5-base"}
    if with_prompt:
        hcfg["prompt"] = "<pad> Determine if the hypothesis is true given the premise?\n\nPremise: {text1}\n\nHypothesis: {text2}"
    (mdir / "config.json").write_text(json.dumps(hcfg), encoding="utf-8")
    return base, model


def test_native_loader_matches_reference_model(tmp_path):
    from intelkb.nli import HHEMScorer

    base, ref = _tiny_bundle(tmp_path)
    sc = HHEMScorer(base, threads=1, impl="native")
    pairs = [("The Payments Gateway is owned by Finance IT since March 2026.", "Finance IT owns the Payments Gateway."),
             ("Finance IT owns", "Finance IT does not own")]
    got = sc.score(pairs)
    # reference: the same computation done by hand on the original model
    texts = [sc.prompt.format(text1=p, text2=h) for p, h in pairs]
    enc = sc.tokenizer(texts, return_tensors="pt", padding=True)
    ref.eval()
    with torch.no_grad():
        want = torch.softmax(ref(**enc).logits[:, 0, :], dim=-1)[:, 1].tolist()
    assert got == pytest.approx(want, abs=1e-5)
    assert all(0.0 <= x <= 1.0 for x in got)


def test_prompt_read_from_code_when_config_lacks_it(tmp_path):
    from intelkb.nli import HHEM_PROMPT, _hhem_prompt

    base, _ = _tiny_bundle(tmp_path, with_prompt=False)
    mdir = base / "model"
    assert _hhem_prompt(mdir) == HHEM_PROMPT
    (mdir / "configuration_hhem_v2.py").write_text(
        'class HHEMv2Config:\n    def __init__(self, foundation="x", prompt="Custom {text1} / {text2}"):\n        pass\n',
        encoding="utf-8")
    assert _hhem_prompt(mdir) == "Custom {text1} / {text2}"


def test_mismatched_weights_fail_loudly_and_kb_falls_back_to_llm(tmp_path):
    from safetensors.torch import save_file

    from intelkb import config, nli

    base, _ = _tiny_bundle(tmp_path)
    save_file({"t5.something.else": torch.zeros(2)}, str(base / "model" / "model.safetensors"))
    res = nli.smoke_test(base, threads=1)
    assert res["ok"] is False and "do not match" in res["error"]
    s = config.load(overrides={"meaning": {"engine": "hhem", "model_path": str(base)}})
    nli._CACHE.clear()
    assert nli.model_available(s)
    assert nli.engine(s) == "llm"                  # load failed -> LLM meaning check
    assert nli.get_scorer(s) is None and "do not match" in (nli.load_error(s) or "")
    nli._CACHE.clear()


def test_smoke_test_reports_scores(tmp_path):
    from intelkb import nli

    base, _ = _tiny_bundle(tmp_path)
    res = nli.smoke_test(base, threads=1)
    assert res["supported"] is not None and res["negated"] is not None and res["impl"] == "native"
    # random tiny weights: ok may be either way; the real model is checked by the Windows build
    assert res["error"] is None or "did not score above" in res["error"]
