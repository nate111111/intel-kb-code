# transformers 5.24.1: API reference for intelkb

- Package: `transformers` version **5.24.1** (installed in the build venv; the bundle locks the same version)
- Import as: `transformers`
- Licence: Apache 2.0 License
- Summary: Transformers: the model-definition framework for state-of-the-art machine learning models in text, vision, audio, and multimodal models, for both inference and training.
- Homepage: https://github.com/huggingface/transformers

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/transformers/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `transformers.AutoModelForSequenceClassification` | intelkb/nli.py:81 |
| `transformers.AutoModelForSequenceClassification.from_pretrained` | intelkb/nli.py:83 |
| `transformers.AutoTokenizer` | intelkb/nli.py:89 |
| `transformers.AutoTokenizer.from_pretrained` | intelkb/nli.py:114 |
| `transformers.T5Config` | intelkb/nli.py:89 |
| `transformers.T5Config.from_pretrained` | intelkb/nli.py:99 |
| `transformers.T5ForTokenClassification` | intelkb/nli.py:89 |

## Names intelkb uses

### `transformers.AutoModelForSequenceClassification` (class)

Defined as `transformers.models.auto.modeling_auto.AutoModelForSequenceClassification` in `transformers/models/auto/modeling_auto.py:2417`.

Signature: `AutoModelForSequenceClassification(*args, **kwargs) -> None`

```text
This is a generic model class that will be instantiated as one of the model classes of the library (with a sequence classification head) when created
with the [`~AutoModelForSequenceClassification.from_pretrained`] class method or the [`~AutoModelForSequenceClassification.from_config`] class
method.

This class cannot be instantiated directly using `__init__()` (throws an error).
```

Public members:


#### `AutoModelForSequenceClassification.__init__(self, *args, **kwargs) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `AutoModelForSequenceClassification.from_config(**kwargs)`

```text
Instantiates one of the model classes of the library (with a sequence classification head) from a configuration.

Note:
    Loading a model from its configuration file does **not** load the model weights. It only affects the
    model's configuration. Use [`~AutoModelForSequenceClassification.from_pretrained`] to load the model weights.

Args:
    config ([`PreTrainedConfig`]):
        The model class to instantiate is selected based on the configuration class:

        - [`AXK1Config`] configuration class: [`AXK1ForSequenceClassification`] (AXK1Config model)
        - [`AXK2Config`] configuration class: [`AXK2ForSequenceClassification`] (AXK2Config model)
        - [`AlbertConfig`] configuration class: [`AlbertForSequenceClassification`] (AlbertConfig model)
        - [`ArceeConfig`] configuration class: [`ArceeForSequenceClassification`] (ArceeConfig model)
        - [`BartConfig`] configuration class: [`BartForSequenceClassification`] (BartConfig model)
        - [`BertConfig`] configuration class: [`BertForSequenceClassification`] (BertConfig model)
        - [`BigBirdConfig`] configuration class: [`BigBirdForSequenceClassification`] (BigBirdConfig model)
        - [`BigBirdPegasusConfig`] configuration class: [`BigBirdPegasusForSequenceClassification`] (BigBirdPegasusConfig model)
        - [`BioGptConfig`] configuration class: [`BioGptForSequenceClassification`] (BioGptConfig model)
        - [`BloomConfig`] configuration class: [`BloomForSequenceClassification`] (Bloom
... (docstring cut; full text in the package source or upstream/)
```

#### `AutoModelForSequenceClassification.from_pretrained(*model_args, **kwargs)` (used by intelkb)

```text
Instantiate one of the model classes of the library (with a sequence classification head) from a pretrained model.

The model class to instantiate is selected based on the `model_type` property of the config object (either
passed as an argument or loaded from `pretrained_model_name_or_path` if possible), or when it's missing, by
falling back to using pattern matching on `pretrained_model_name_or_path`:

    - **albert** -- [`AlbertForSequenceClassification`] (AlbertConfig model)
    - **arcee** -- [`ArceeForSequenceClassification`] (ArceeConfig model)
    - **axk1** -- [`AXK1ForSequenceClassification`] (AXK1Config model)
    - **axk2** -- [`AXK2ForSequenceClassification`] (AXK2Config model)
    - **bart** -- [`BartForSequenceClassification`] (BartConfig model)
    - **bert** -- [`BertForSequenceClassification`] (BertConfig model)
    - **big_bird** -- [`BigBirdForSequenceClassification`] (BigBirdConfig model)
    - **bigbird_pegasus** -- [`BigBirdPegasusForSequenceClassification`] (BigBirdPegasusConfig model)
    - **biogpt** -- [`BioGptForSequenceClassification`] (BioGptConfig model)
    - **bloom** -- [`BloomForSequenceClassification`] (BloomConfig model)
    - **camembert** -- [`CamembertForSequenceClassification`] (CamembertConfig model)
    - **canine** -- [`CanineForSequenceClassification`] (CanineConfig model)
    - **cohere_compass_text** -- [`CohereCompassTextForSequenceClassification`] (CohereCompassTextConfig model)
    - **convbert** -- [`ConvBertForSequenceClassi
... (docstring cut; full text in the package source or upstream/)
```

#### `AutoModelForSequenceClassification.register(config_class, model_class, exist_ok=False) -> None` (name used in intelkb)

```text
Register a new model for this class.

Args:
    config_class ([`PreTrainedConfig`]):
        The configuration corresponding to the model to register.
    model_class ([`PreTrainedModel`]):
        The model to register.
```

### `transformers.AutoModelForSequenceClassification.from_pretrained` (function)

Defined as `transformers.models.auto.auto_factory._BaseAutoModelClass.from_pretrained` in `transformers/models/auto/auto_factory.py:260`.

Signature: `from_pretrained(*model_args, **kwargs)`

```text
Instantiate one of the model classes of the library (with a sequence classification head) from a pretrained model.

The model class to instantiate is selected based on the `model_type` property of the config object (either
passed as an argument or loaded from `pretrained_model_name_or_path` if possible), or when it's missing, by
falling back to using pattern matching on `pretrained_model_name_or_path`:

    - **albert** -- [`AlbertForSequenceClassification`] (AlbertConfig model)
    - **arcee** -- [`ArceeForSequenceClassification`] (ArceeConfig model)
    - **axk1** -- [`AXK1ForSequenceClassification`] (AXK1Config model)
    - **axk2** -- [`AXK2ForSequenceClassification`] (AXK2Config model)
    - **bart** -- [`BartForSequenceClassification`] (BartConfig model)
    - **bert** -- [`BertForSequenceClassification`] (BertConfig model)
    - **big_bird** -- [`BigBirdForSequenceClassification`] (BigBirdConfig model)
    - **bigbird_pegasus** -- [`BigBirdPegasusForSequenceClassification`] (BigBirdPegasusConfig model)
    - **biogpt** -- [`BioGptForSequenceClassification`] (BioGptConfig model)
    - **bloom** -- [`BloomForSequenceClassification`] (BloomConfig model)
    - **camembert** -- [`CamembertForSequenceClassification`] (CamembertConfig model)
    - **canine** -- [`CanineForSequenceClassification`] (CanineConfig model)
    - **cohere_compass_text** -- [`CohereCompassTextForSequenceClassification`] (CohereCompassTextConfig model)
    - **convbert** -- [`ConvBertForSequenceClassification`] (ConvBertConfig model)
    - **ctrl** -- [`CTRLForSequenceClassification`] (CTRLConfig model)
    - **data2vec-text** -- [`Data2VecTextForSequenceClassification`] (Data2VecTextConfig model)
    - **deberta** -- [`DebertaForSequenceClassification`] (DebertaConfig model)
    - **deberta-v2** -- [`DebertaV2ForSequenceClassification`] (DebertaV2Config model)
    - **deepseek_v2** -- [`DeepseekV2ForSequenceClassification`] (DeepseekV2Config model)
    - **deepseek_v3** -- [`DeepseekV3ForSequenceClassification`] (DeepseekV3Config model)
    - **diffllama** -- [`DiffLlamaForSequenceClassification`] (DiffLlamaConfig model)
    - **distilbert** -- [`DistilBertForSequenceClassification`] (DistilBertConfig model)
    - **doge** -- [`DogeForSequenceClassification`] (DogeConfig model)
    - **electra** -- [`ElectraForSequenceClassification`] (ElectraConfig model)
    - **ernie** -- [`ErnieForSequenceClassification`] (ErnieConfig model)
    - **esm** -- [`EsmForSequenceClassification`] (EsmConfig model)
    - **esmc** -- [`EsmcForSequenceClassification`] (EsmcConfig model)
    - **eurobert** -- [`EuroBertForSequenceClassification`] (EuroBertConfig model)
    - **exaone4** -- [`Exaone4ForSequenceClassification`] (Exaone4Config model)
    - **falcon** -- [`FalconForSequenceClassification`] (FalconConfig model)
    - **flaubert** -- [`FlaubertForSequenceClassification`] (FlaubertConfig model)
    - **fnet** -- [`FNetForSequenceClassification`] (FNetConfig model)
    - **funnel** -- [`FunnelForSequenceClassification`] (FunnelConfig model)
    - **gemma** -- [`GemmaForSequenceClassification`] (GemmaConfig model)
    - **gemma2** -- [`Gemma2ForSequenceClassification`] (Gemma2Config model)
    - **gemma3** -- [`Gemma3ForSequenceClassification`] (Gemma3Config model)
    - **gemma3_text** -- [`Gemma3TextForSequenceClassification`] (Gemma3TextConfig model)
    - **glm** -- [`GlmForSequenceClassification`] (GlmConfig model)
    - **glm4** -- [`Glm4ForSequenceClassification`] (Glm4Config model)
    - **gpt-sw3** -- [`GPT2ForSequenceClassification`] (GPT2Config model)
    - **gpt2** -- [`GPT2ForSequenceClassification`] (GPT2Config model)
    - **gpt_bigcode** -- [`GPTBigCodeForSequenceClassification`] (GPTBigCodeConfig model)
    - **gpt_neo** -- [`GPTNeoForSequenceClassification`] (GPTNeoConfig model)
    - **gpt_neox** -- [`GPTNeoXForSequenceClassification`] (GPTNeoXConfig model)
    - **gpt_oss** -- [`GptOssForSequenceClassification`] (GptOssConfig model)
    - **gptj** -- [`GPTJForSequenceClassification`] (GPTJConfig model)
    - **gte** -- [`GteForSequenceClassification`] (GteConfig model)
    - **helium** -- [`HeliumForSequenceClassification`] (HeliumConfig model)
    - **hunyuan_v1_dense** -- [`HunYuanDenseV1ForSequenceClassification`] (HunYuanDenseV1Config model)
    - **hunyuan_v1_moe** -- [`HunYuanMoEV1ForSequenceClassification`] (HunYuanMoEV1Config model)
    - **ibert** -- [`IBertForSequenceClassification`] (IBertConfig model)
    - **jamba** -- [`JambaForSequenceClassification`] (JambaConfig model)
    - **jetmoe** -- [`JetMoeForSequenceClassification`] (JetMoeConfig model)
    - **jina_embeddings_v3** -- [`JinaEmbeddingsV3ForSequenceClassification`] (JinaEmbeddingsV3Config model)
    - **layoutlm** -- [`LayoutLMForSequenceClassification`] (LayoutLMConfig model)
    - **layoutlmv2** -- [`LayoutLMv2ForSequenceClassification`] (LayoutLMv2Config model)
    - **layoutlmv3** -- [`LayoutLMv3ForSequenceClassification`] (LayoutLMv3Config model)
    - **lilt** -- [`LiltForSequenceClassification`] (LiltConfig model)
    - **llama** -- [`LlamaForSequenceClassification`] (LlamaConfig model)
    - **longformer** -- [`LongformerForSequenceClassification`] (LongformerConfig model)
    - **luke** -- [`LukeForSequenceClassification`] (LukeConfig model)
    - **markuplm** -- [`MarkupLMForSequenceClassification`] (MarkupLMConfig model)
    - **mbart** -- [`MBartForSequenceClassification`] (MBartConfig model)
    - **megatron-bert** -- [`MegatronBertForSequenceClassification`] (MegatronBertConfig model)
    - **minicpm3** -- [`MiniCPM3ForSequenceClassification`] (MiniCPM3Config model)
    - **minimax** -- [`MiniMaxForSequenceClassification`] (MiniMaxConfig model)
    - **ministral** -- [`MinistralForSequenceClassification`] (MinistralConfig model)
    - **ministral3** -- [`Ministral3ForSequenceClassification`] (Ministral3Config model)
    - **mistral** -- [`MistralForSequenceClassification`] (MistralConfig model)
    - **mistral4** -- [`Mi
... (docstring cut; full text in the package source or upstream/)
```

### `transformers.AutoTokenizer` (class)

Defined as `transformers.models.auto.tokenization_auto.AutoTokenizer` in `transformers/models/auto/tokenization_auto.py:661`.

Signature: `AutoTokenizer()`

```text
This is a generic tokenizer class that will be instantiated as one of the tokenizer classes of the library when
created with the [`AutoTokenizer.from_pretrained`] class method.

This class cannot be instantiated directly using `__init__()` (throws an error).
```

Public members:


#### `AutoTokenizer.__init__(self)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `AutoTokenizer.from_pretrained(pretrained_model_name_or_path, *inputs, **kwargs) -> transformers.tokenization_utils_tokenizers.TokenizersBackend | None` (used by intelkb)

```text
Instantiate one of the tokenizer classes of the library from a pretrained model vocabulary.

The tokenizer class to instantiate is selected based on the `model_type` property of the config object (either
passed as an argument or loaded from `pretrained_model_name_or_path` if possible), or when it's missing, by
falling back to using pattern matching on `pretrained_model_name_or_path`:

    - **EvollaModel** -- [`TokenizersBackend`] (EvollaConfig model)
    - **aimv2** -- [`CLIPTokenizer`] (Aimv2Config model)
    - **albert** -- [`AlbertTokenizer`] (AlbertConfig model)
    - **align** -- [`BertTokenizer`] (AlignConfig model)
    - **aria** -- [`TokenizersBackend`] (AriaConfig model)
    - **audioflamingo3** -- [`Qwen2Tokenizer`] (AudioFlamingo3Config model)
    - **aya_vision** -- [`CohereTokenizer`] (AyaVisionConfig model)
    - **bark** -- [`BertTokenizer`] (BarkConfig model)
    - **bart** -- [`RobertaTokenizer`] (BartConfig model)
    - **beam** -- [`TokenizersBackend`] (BeamConfig model)
    - **bert** -- [`BertTokenizer`] (BertConfig model)
    - **bert-generation** -- [`None`] (BertGenerationConfig model)
    - **big_bird** -- [`BigBirdTokenizer`] (BigBirdConfig model)
    - **bigbird_pegasus** -- [`TokenizersBackend`] (BigBirdPegasusConfig model)
    - **biogpt** -- [`BioGptTokenizer`] (BioGptConfig model)
    - **blenderbot** -- [`BlenderbotTokenizer`] (BlenderbotConfig model)
    - **blenderbot-small** -- [`BlenderbotSmallTokenizer`] (BlenderbotSmallConfig model)
... (docstring cut; full text in the package source or upstream/)
```

#### `AutoTokenizer.register(config_class, tokenizer_class=None, slow_tokenizer_class=None, fast_tokenizer_class=None, exist_ok=False)` (name used in intelkb)

```text
Register a new tokenizer in this mapping.

Args:
    config_class ([`PreTrainedConfig`]):
        The configuration corresponding to the model to register.
    tokenizer_class: The tokenizer class to register (V5 - preferred parameter).
    slow_tokenizer_class: (Deprecated) The slow tokenizer to register.
    fast_tokenizer_class: (Deprecated) The fast tokenizer to register.
```

### `transformers.AutoTokenizer.from_pretrained` (function)

Defined as `transformers.models.auto.tokenization_auto.AutoTokenizer.from_pretrained` in `transformers/models/auto/tokenization_auto.py:675`.

Signature: `from_pretrained(pretrained_model_name_or_path, *inputs, **kwargs) -> transformers.tokenization_utils_tokenizers.TokenizersBackend | None`

```text
Instantiate one of the tokenizer classes of the library from a pretrained model vocabulary.

The tokenizer class to instantiate is selected based on the `model_type` property of the config object (either
passed as an argument or loaded from `pretrained_model_name_or_path` if possible), or when it's missing, by
falling back to using pattern matching on `pretrained_model_name_or_path`:

    - **EvollaModel** -- [`TokenizersBackend`] (EvollaConfig model)
    - **aimv2** -- [`CLIPTokenizer`] (Aimv2Config model)
    - **albert** -- [`AlbertTokenizer`] (AlbertConfig model)
    - **align** -- [`BertTokenizer`] (AlignConfig model)
    - **aria** -- [`TokenizersBackend`] (AriaConfig model)
    - **audioflamingo3** -- [`Qwen2Tokenizer`] (AudioFlamingo3Config model)
    - **aya_vision** -- [`CohereTokenizer`] (AyaVisionConfig model)
    - **bark** -- [`BertTokenizer`] (BarkConfig model)
    - **bart** -- [`RobertaTokenizer`] (BartConfig model)
    - **beam** -- [`TokenizersBackend`] (BeamConfig model)
    - **bert** -- [`BertTokenizer`] (BertConfig model)
    - **bert-generation** -- [`None`] (BertGenerationConfig model)
    - **big_bird** -- [`BigBirdTokenizer`] (BigBirdConfig model)
    - **bigbird_pegasus** -- [`TokenizersBackend`] (BigBirdPegasusConfig model)
    - **biogpt** -- [`BioGptTokenizer`] (BioGptConfig model)
    - **blenderbot** -- [`BlenderbotTokenizer`] (BlenderbotConfig model)
    - **blenderbot-small** -- [`BlenderbotSmallTokenizer`] (BlenderbotSmallConfig model)
    - **blip** -- [`BertTokenizer`] (BlipConfig model)
    - **blip-2** -- [`GPT2Tokenizer`] (Blip2Config model)
    - **bridgetower** -- [`RobertaTokenizer`] (BridgeTowerConfig model)
    - **bros** -- [`BertTokenizer`] (BrosConfig model)
    - **camembert** -- [`CamembertTokenizer`] (CamembertConfig model)
    - **canary** -- [`TokenizersBackend`] (CanaryConfig model)
    - **canine** -- [`CanineTokenizer`] (CanineConfig model)
    - **chinese_clip** -- [`BertTokenizer`] (ChineseCLIPConfig model)
    - **clap** -- [`RobertaTokenizer`] (ClapConfig model)
    - **clip** -- [`CLIPTokenizer`] (CLIPConfig model)
    - **clipseg** -- [`CLIPTokenizer`] (CLIPSegConfig model)
    - **clvp** -- [`ClvpTokenizer`] (ClvpConfig model)
    - **codegen** -- [`GPT2Tokenizer`] (CodeGenConfig model)
    - **cohere** -- [`CohereTokenizer`] (CohereConfig model)
    - **cohere2** -- [`CohereTokenizer`] (Cohere2Config model)
    - **cohere_asr** -- [`TokenizersBackend`] (CohereAsrConfig model)
    - **colqwen2** -- [`Qwen2Tokenizer`] (ColQwen2Config model)
    - **convbert** -- [`BertTokenizer`] (ConvBertConfig model)
    - **cosmos3_omni** -- [`Qwen2Tokenizer`] (Cosmos3OmniConfig model)
    - **cpmant** -- [`CpmAntTokenizer`] (CpmAntConfig model)
    - **ctrl** -- [`CTRLTokenizer`] (CTRLConfig model)
    - **data2vec-audio** -- [`Wav2Vec2CTCTokenizer`] (Data2VecAudioConfig model)
    - **data2vec-text** -- [`RobertaTokenizer`] (Data2VecTextConfig model)
    - **dbrx** -- [`GPT2Tokenizer`] (DbrxConfig model)
    - **deberta** -- [`DebertaTokenizer`] (DebertaConfig model)
    - **deberta-v2** -- [`DebertaV2Tokenizer`] (DebertaV2Config model)
    - **dia** -- [`DiaTokenizer`] (DiaConfig model)
    - **diffusion_gemma** -- [`GemmaTokenizer`] (DiffusionGemmaConfig model)
    - **distilbert** -- [`BertTokenizer`] (DistilBertConfig model)
    - **dots3_note** -- [`Qwen2Tokenizer`] (Dots3NoteConfig model)
    - **dpr** -- [`DPRQuestionEncoderTokenizer`] (DPRConfig model)
    - **electra** -- [`BertTokenizer`] (ElectraConfig model)
    - **emu3** -- [`GPT2Tokenizer`] (Emu3Config model)
    - **ernie** -- [`BertTokenizer`] (ErnieConfig model)
    - **ernie4_5** -- [`TokenizersBackend`] (Ernie4_5Config model)
    - **ernie4_5_moe** -- [`TokenizersBackend`] (Ernie4_5_MoeConfig model)
    - **esm** -- [`EsmTokenizer`] (EsmConfig model)
    - **esmc** -- [`EsmcTokenizer`] (EsmcConfig model)
    - **esmfold2** -- [`EsmcTokenizer`] (EsmFold2Config model)
    - **falcon_mamba** -- [`GPTNeoXTokenizer`] (FalconMambaConfig model)
    - **fastspeech2_conformer** -- [`None`] (FastSpeech2ConformerConfig model)
    - **flaubert** -- [`FlaubertTokenizer`] (FlaubertConfig model)
    - **flava** -- [`BertTokenizer`] (FlavaConfig model)
    - **flex_olmo** -- [`TokenizersBackend`] (FlexOlmoConfig model)
    - **florence2** -- [`BartTokenizer`] (Florence2Config model)
    - **fnet** -- [`FNetTokenizer`] (FNetConfig model)
    - **fsmt** -- [`FSMTTokenizer`] (FSMTConfig model)
    - **fun_asr_nano** -- [`Qwen2Tokenizer`] (FunAsrNanoConfig model)
    - **funnel** -- [`FunnelTokenizer`] (FunnelConfig model)
    - **fuyu** -- [`TokenizersBackend`] (FuyuConfig model)
    - **gemma** -- [`GemmaTokenizer`] (GemmaConfig model)
    - **gemma2** -- [`GemmaTokenizer`] (Gemma2Config model)
    - **gemma3** -- [`GemmaTokenizer`] (Gemma3Config model)
    - **gemma3_text** -- [`GemmaTokenizer`] (Gemma3TextConfig model)
    - **gemma3n** -- [`GemmaTokenizer`] (Gemma3nConfig model)
    - **gemma3n_text** -- [`GemmaTokenizer`] (Gemma3nTextConfig model)
    - **git** -- [`BertTokenizer`] (GitConfig model)
    - **glm** -- [`TokenizersBackend`] (GlmConfig model)
    - **glm4** -- [`TokenizersBackend`] (Glm4Config model)
    - **glm4_moe** -- [`TokenizersBackend`] (Glm4MoeConfig model)
    - **glm4_moe_lite** -- [`TokenizersBackend`] (Glm4MoeLiteConfig model)
    - **glm4v** -- [`TokenizersBackend`] (Glm4vConfig model)
    - **glm4v_moe** -- [`TokenizersBackend`] (Glm4vMoeConfig model)
    - **glm_image** -- [`TokenizersBackend`] (GlmImageConfig model)
    - **glmasr** -- [`TokenizersBackend`] (GlmAsrConfig model)
    - **got_ocr2** -- [`TokenizersBackend`] (GotOcr2Config model)
    - **gpt-sw3** -- [`None`] (GPT2Config model)
    - **gpt2** -- [`GPT2Tokenizer`] (GPT2Config model)
    - **gpt_bigcode** -- [`TokenizersBackend`] (GPTBigCodeConfig model)
    - **gpt_neo** -- [`GPT2Tokenizer`] (GPTNeoConfig model)
    - **gpt_neox** -- [`GPTNeoXTokenizer`] (GPTNeoXConfig model)
    - **gpt_neo
... (docstring cut; full text in the package source or upstream/)
```

### `transformers.T5Config` (class)

Defined as `transformers.models.t5.configuration_t5.T5Config` in `transformers/models/t5/configuration_t5.py:22`.

Signature: `T5Config(transformers_version: 'str | None' = None, architectures: 'list[str] | None' = None, output_hidden_states: 'bool | None' = False, return_dict: 'bool | None' = True, dtype: 'str | torch.dtype | None' = None, chunk_size_feed_forward: 'int' = 0, id2label: 'dict[int, str] | dict[str, str] | None' = None, label2id: 'dict[str, int] | dict[str, str] | None' = None, problem_type: "Literal['regression', 'single_label_classification', 'multi_label_classification'] | None" = None, *, is_encoder_decoder: bool = True, vocab_size: int = 32128, d_model: int = 512, d_kv: int = 64, d_ff: int = 2048, num_layers: int = 6, num_decoder_layers: int | None = None, num_heads: int = 8, relative_attention_num_buckets: int = 32, relative_attention_max_distance: int = 128, dropout_rate: float | int = 0.1, layer_norm_epsilon: float = 1e-06, initializer_factor: float = 1.0, feed_forward_proj: str = 'relu', use_cache: bool = True, pad_token_id: int | None = 0, eos_token_id: int | list[int] | None = 1, classifier_dropout: float | int = 0.0, is_decoder: bool = False) -> None`

```text
This is the configuration class to store the configuration of a T5Model. It is used to instantiate a T5
model according to the specified arguments, defining the model architecture. Instantiating a configuration with the
defaults will yield a similar configuration to that of the [google-t5/t5-small](https://huggingface.co/google-t5/t5-small)

Configuration objects inherit from [`PreTrainedConfig`] and can be used to control the model outputs. Read the
documentation from [`PreTrainedConfig`] for more information.

Args:
    is_encoder_decoder (`bool`, *optional*, defaults to `True`):
        Whether the model is used as an encoder/decoder or not.
    vocab_size (`int`, *optional*, defaults to `32128`):
        Vocabulary size of the model. Defines the number of different tokens that can be represented by the `input_ids`.
    d_model (`int`, *optional*, defaults to `512`):
        Size of the encoder layers and the pooler layer.
    d_kv (`int`, *optional*, defaults to `64`):
        Size of the key, query, value projections per attention head. The `inner_dim` of the projection layer will
        be defined as `num_heads * d_kv`.
    d_ff (`int`, *optional*, defaults to `2048`):
        Dimension of the MLP representations.
    num_layers (`int`, *optional*, defaults to `6`):
        Number of hidden layers in the Transformer decoder.
    num_decoder_layers (`int`, *optional*):
        Number of hidden layers in the Transformer decoder. Will use the same value as `num_layers` if not set.
    num_heads (`int`, *optional*, defaults to `8`):
        Number of attention heads for each attention layer in the Transformer decoder.
    relative_attention_num_buckets (`int`, *optional*, defaults to 32):
        The number of buckets to use for each attention layer.
    relative_attention_max_distance (`int`, *optional*, defaults to 128):
        The maximum distance of the longer sequences for the bucket separation.
    dropout_rate (`Union[float, int]`, *optional*, defaults to `0.1`):
        The ratio for all dropout layers.
    layer_norm_epsilon (`float`, *optional*, defaults to `1e-06`):
        The epsilon used by the layer normalization layers.
    initializer_factor (`float`, *optional*, defaults to `1.0`):
        A factor for initializing all weight matrices (should be kept to 1, used internally for initialization
        testing).
    feed_forward_proj (`string`, *optional*, defaults to `"relu"`):
        Type of feed forward layer to be used. Should be one of `"relu"` or `"gated-gelu"`. T5v1.1 uses the
        `"gated-gelu"` feed forward projection. Original T5 uses `"relu"`.
    use_cache (`bool`, *optional*, defaults to `True`):
        Whether or not the model should return the last key/values attentions (not used by all models). Only
        relevant if `config.is_decoder=True` or when the model is a decoder-only generative model.
    pad_token_id (`int`, *optional*, defaults to `0`):
        Token id used for padding in the vocabulary.
    eos_token_id (`Union[int, list[int]]`, *optional*, defaults to `1`):
        Token id used for end-of-stream in the vocabulary.
    classifier_dropout (`Union[float, int]`, *optional*, defaults to `0.0`):
        The dropout ratio for classifier.
    is_decoder (`bool`, *optional*, defaults to `False`):
        Whether the model is used as a decoder or not. If `False`, the model is used as an encoder.
```

Public members:


#### `T5Config.__init__(self, transformers_version: 'str | None' = None, architectures: 'list[str] | None' = None, output_hidden_states: 'bool | None' = False, return_dict: 'bool | None' = True, dtype: 'str | torch.dtype | None' = None, chunk_size_feed_forward: 'int' = 0, id2label: 'dict[int, str] | dict[str, str] | None' = None, label2id: 'dict[str, int] | dict[str, str] | None' = None, problem_type: "Literal['regression', 'single_label_classification', 'multi_label_classification'] | None" = None, *, is_encoder_decoder: bool = True, vocab_size: int = 32128, d_model: int = 512, d_kv: int = 64, d_ff: int = 2048, num_layers: int = 6, num_decoder_layers: int | None = None, num_heads: int = 8, relative_attention_num_buckets: int = 32, relative_attention_max_distance: int = 128, dropout_rate: float | int = 0.1, layer_norm_epsilon: float = 1e-06, initializer_factor: float = 1.0, feed_forward_proj: str = 'relu', use_cache: bool = True, pad_token_id: int | None = 0, eos_token_id: int | list[int] | None = 1, classifier_dropout: float | int = 0.0, is_decoder: bool = False) -> None` (name used in intelkb)

```text
Args:
is_encoder_decoder (`bool`, *optional*, defaults to `True`):
    Whether the model is used as an encoder/decoder or not.
vocab_size (`int`, *optional*, defaults to `32128`):
    Vocabulary size of the model. Defines the number of different tokens that can be represented by the `input_ids`.
d_model (`int`, *optional*, defaults to `512`):
    Size of the encoder layers and the pooler layer.
d_kv (`int`, *optional*, defaults to `64`):
    Size of the key, query, value projections per attention head. The `inner_dim` of the projection layer will
    be defined as `num_heads * d_kv`.
d_ff (`int`, *optional*, defaults to `2048`):
    Dimension of the MLP representations.
num_layers (`int`, *optional*, defaults to `6`):
    Number of hidden layers in the Transformer decoder.
num_decoder_layers (`int`, *optional*):
    Number of hidden layers in the Transformer decoder. Will use the same value as `num_layers` if not set.
num_heads (`int`, *optional*, defaults to `8`):
    Number of attention heads for each attention layer in the Transformer decoder.
relative_attention_num_buckets (`int`, *optional*, defaults to 32):
    The number of buckets to use for each attention layer.
relative_attention_max_distance (`int`, *optional*, defaults to 128):
    The maximum distance of the longer sequences for the bucket separation.
dropout_rate (`Union[float, int]`, *optional*, defaults to `0.1`):
    The ratio for all dropout layers.
layer_norm_epsilon (`float`, *optional*, defaults to `1e-06
... (docstring cut; full text in the package source or upstream/)
```
- `allow_global_per_layer_attribute_access` property
- `architectures` = NoneType
- `attribute_map` = dict
- `base_config_key` = str
- `base_model_ep_plan` = NoneType
- `base_model_fsdp_plan` = dict
- `base_model_pp_plan` = NoneType
- `base_model_tp_plan` = NoneType
- `chunk_size_feed_forward` = int
- `classifier_dropout` = float

#### `T5Config.convert_rope_params_to_dict(self: 'PreTrainedConfig', **kwargs) -> dict[str, typing.Any]`

- `d_ff` = int
- `d_kv` = int
- `d_model` = int

#### `T5Config.default_config_fields()`

```text
Gets default values for each annotated fields in a dataclass, used to save diff-dict.
For configs that are created in v4 with custom `__init__`, it will return
an empty dict, thus saving all keys in `self.__dict__`. For newer config, it will
return keys that have defaults declared as a fields, rather than in `__post_init__`,
which filters out only these specific fields from serialized json file.
```
- `default_rope_type` = str
- `default_theta` = float

#### `T5Config.dict_dtype_to_str(self, d: 'dict[str, Any]') -> 'None'`

```text
Checks whether the passed dictionary and its nested dicts have a *dtype* key and if it's not None,
converts torch.dtype to a string of just the type. For example, `torch.float32` get converted into *"float32"*
string, which can then be stored in the json format.
```
- `dropout_rate` = float
- `dtype` = NoneType (name used in intelkb)
- `eos_token_id` = int
- `extra_config_files` = tuple
- `extra_files` = tuple
- `feed_forward_proj` = str

#### `T5Config.from_dict(config_dict: 'dict[str, Any]', **kwargs) -> 'SpecificPreTrainedConfigType'`

```text
Instantiates a [`PreTrainedConfig`] from a Python dictionary of parameters.

Args:
    config_dict (`dict[str, Any]`):
        Dictionary that will be used to instantiate the configuration object. Such a dictionary can be
        retrieved from a pretrained checkpoint by leveraging the [`~PreTrainedConfig.get_config_dict`] method.
    kwargs (`dict[str, Any]`):
        Additional parameters from which to initialize the configuration object.

Returns:
    [`PreTrainedConfig`]: The configuration object instantiated from those parameters.
```

#### `T5Config.from_json_file(json_file: 'str | os.PathLike') -> 'SpecificPreTrainedConfigType'`

```text
Instantiates a [`PreTrainedConfig`] from the path to a JSON file of parameters.

Args:
    json_file (`str` or `os.PathLike`):
        Path to the JSON file containing the parameters.

Returns:
    [`PreTrainedConfig`]: The configuration object instantiated from that JSON file.
```

#### `T5Config.from_pretrained(pretrained_model_name_or_path: 'str | os.PathLike', cache_dir: 'str | os.PathLike | None' = None, force_download: 'bool' = False, local_files_only: 'bool' = False, token: 'str | bool | None' = None, revision: 'str' = 'main', **kwargs) -> 'SpecificPreTrainedConfigType'` (used by intelkb)

```text
Instantiate a [`PreTrainedConfig`] (or a derived class) from a pretrained model configuration.

Args:
    pretrained_model_name_or_path (`str` or `os.PathLike`):
        This can be either:

        - a string, the *model id* of a pretrained model configuration hosted inside a model repo on
          huggingface.co.
        - a path to a *directory* containing a configuration file saved using the
          [`~PreTrainedConfig.save_pretrained`] method, e.g., `./my_model_directory/`.
        - a path to a saved configuration JSON *file*, e.g., `./my_model_directory/configuration.json`.
    cache_dir (`str` or `os.PathLike`, *optional*):
        Path to a directory in which a downloaded pretrained model configuration should be cached if the
        standard cache should not be used.
    force_download (`bool`, *optional*, defaults to `False`):
        Whether or not to force to (re-)download the configuration files and override the cached versions if
        they exist.
    proxies (`dict[str, str]`, *optional*):
        A dictionary of proxy servers to use by protocol or endpoint, e.g., `{'http': 'foo.bar:3128',
        'http://hostname': 'foo.bar:4012'}.` The proxies are used on each request.
    token (`str` or `bool`, *optional*):
        The token to use as HTTP bearer authorization for remote files. If `True`, or not specified, will use
        the token generated when running `hf auth login` (stored in `~/.huggingface`).
    revision (`str`, *optional*, defaults to `"main
... (docstring cut; full text in the package source or upstream/)
```

#### `T5Config.get_config_dict(pretrained_model_name_or_path: 'str | os.PathLike', **kwargs) -> 'tuple[dict[str, Any], dict[str, Any]]'`

```text
From a `pretrained_model_name_or_path`, resolve to a dictionary of parameters, to be used for instantiating a
[`PreTrainedConfig`] using `from_dict`.

Parameters:
    pretrained_model_name_or_path (`str` or `os.PathLike`):
        The identifier of the pre-trained checkpoint from which we want the dictionary of parameters.

Returns:
    `tuple[Dict, Dict]`: The dictionary(ies) that will be used to instantiate the configuration object.
```

#### `T5Config.get_mtp_config(self) -> 'PreTrainedConfig'`

```text
Returns the mtp text config to be used to create the MTP model. Since the MTP layers are created by instantiating
the same classes as the main model, we need to overwrite index-specific properties of the config such as `layer_types`
or `mtp_layer_types` to create the correct mtp layers and avoid indexing issues in the layers (because MTP layers restart
the indexing of layers at 0).
```

#### `T5Config.get_text_config(self, decoder=None, encoder=None) -> 'PreTrainedConfig'`

```text
Returns the text config related to the text input (encoder) or text output (decoder) of the model. The
`decoder` and `encoder` input arguments can be used to specify which end of the model we are interested in,
which is useful on models that have both text input and output modalities.

There are three possible outcomes of using this method:
1. On most models, it returns the original config instance itself.
2. On newer (2024+) composite models, it returns the text section of the config, which is nested under a set
    of valid names.
3. On older (2023-) composite models, it discards decoder-only parameters when `encoder=True` and vice-versa.

Args:
    decoder (`Optional[bool]`, *optional*):
        If set to `True`, then only search for decoder config names.
    encoder (`Optional[bool]`, *optional*):
        If set to `True`, then only search for encoder config names.
```
- `id2label` = NoneType
- `ignore_keys_at_rope_validation` = set
- `initializer_factor` = float

#### `T5Config.is_custom_code() -> 'bool'`

```text
Return whether the current config is custom code, i.e. either code loaded from the hub, or defined in any
user-specific module/session.
```
- `is_decoder` = bool
- `is_encoder_decoder` = bool
- `is_heterogeneous` property

#### `T5Config.is_remote_code() -> 'bool'`

```text
Return whether the current config is custom code, i.e. code loaded from the hub, or class that we just
registered via `register_for_auto_class`.
```
- `label2id` = NoneType
- `layer_norm_epsilon` = float
- `model_type` = str
- `name_or_path` property

#### `T5Config.nested_rope_parameter_keys(self: 'PreTrainedConfig', rope_parameters: transformers.modeling_rope_utils.RopeParameters | dict[str, typing.Any]) -> list[str]`

```text
Return the keys `rope_parameters` is nested under, or an empty list if it is a flat dict. Only the layer
types the config declares count, so a config that declares none is never treated as nested.
```
- `num_decoder_layers` = NoneType
- `num_heads` = int
- `num_labels` property (name used in intelkb): `int` or `None`: The number of labels for classification models, or `None` when `id2label` is not set.
- `num_layers` = int
- `output_attentions` property: `bool`: Whether or not the model should returns all attentions.
- `output_hidden_states` = bool
- `pad_token_id` = int
- `per_layer_attributes` property
- `per_layer_config` property
- `problem_type` = NoneType

#### `T5Config.push_to_hub(self, repo_id: str, *, commit_message: str | None = None, commit_description: str | None = None, private: bool | None = None, token: bool | str | None = None, revision: str | None = None, create_pr: bool = False, max_shard_size: int | str | None = '50GB', tags: list[str] | None = None) -> str`

```text
Upload the configuration file to the 🤗 Model Hub.

Parameters:
    repo_id (`str`):
        The name of the repository you want to push your config to. It should contain your organization name
        when pushing to a given organization.
    commit_message (`str`, *optional*):
        Message to commit while pushing. Will default to `"Upload config"`.
    commit_description (`str`, *optional*):
        The description of the commit that will be created
    private (`bool`, *optional*):
        Whether to make the repo private. If `None` (default), the repo will be public unless the organization's default is private. This value is ignored if the repo already exists.
    token (`bool` or `str`, *optional*):
        The token to use as HTTP bearer authorization for remote files. If `True` (default), will use the token generated
        when running `hf auth login` (stored in `~/.huggingface`).
    revision (`str`, *optional*):
        Branch to push the uploaded files to.
    create_pr (`bool`, *optional*, defaults to `False`):
        Whether or not to create a PR with the uploaded files or directly commit.
    max_shard_size (`int` or `str`, *optional*, defaults to `"50GB"`):
        Only applicable for models. The maximum size for a checkpoint before being sharded. Checkpoints shard
        will then be each of size lower than this size. If expressed as a string, needs to be digits followed
        by a unit (like `"5MB"`).
    tags (`list[str]`, *optional*):
        List of
... (docstring cut; full text in the package source or upstream/)
```

#### `T5Config.register_for_auto_class(auto_class='AutoConfig')`

```text
Register this class with a given auto class. This should only be used for custom configurations as the ones in
the library are already mapped with `AutoConfig`.



Args:
    auto_class (`str` or `type`, *optional*, defaults to `"AutoConfig"`):
        The auto class to register this new configuration with.
```
- `relative_attention_max_distance` = int
- `relative_attention_num_buckets` = int
- `return_dict` = bool
- `rope_scaling` property

#### `T5Config.save_pretrained(self, save_directory: 'str | os.PathLike', push_to_hub: 'bool' = False, **kwargs)`

```text
Save a configuration object to the directory `save_directory`, so that it can be re-loaded using the
[`~PreTrainedConfig.from_pretrained`] class method.

Args:
    save_directory (`str` or `os.PathLike`):
        Directory where the configuration JSON file will be saved (will be created if it does not exist).
    push_to_hub (`bool`, *optional*, defaults to `False`):
        Whether or not to push your model to the Hugging Face model hub after saving it. You can specify the
        repository you want to push to with `repo_id` (will default to the name of `save_directory` in your
        namespace).
    kwargs (`dict[str, Any]`, *optional*):
        Additional key word arguments passed along to the [`~utils.PushToHubMixin.push_to_hub`] method.
```
- `serialize_explicit_per_layer_config` property

#### `T5Config.standardize_rope_params(self: 'PreTrainedConfig') -> None`

```text
Helper to standardize the config's rope params field by ensuring the params are defined for each
later type. For old model the fn will duplicate a single rope param in each layer type (backward compatibility)
```
- `sub_configs` property: Backwards compatible `ClassVar` which is now superseded by more fine-grained `sub_configs_defaults`
- `sub_configs_defaults` = dict

#### `T5Config.to_dict(self) -> 'dict[str, Any]'`

```text
Serializes this instance to a Python dictionary.

Returns:
    `dict[str, Any]`: Dictionary of all the attributes that make up this configuration instance.
```

#### `T5Config.to_diff_dict(self) -> 'dict[str, Any]'`

```text
Removes all attributes from the configuration that correspond to the default config attributes for
better readability, while always retaining the `config` attribute from the class. Serializes to a
Python dictionary.

Returns:
    dict[str, Any]: Dictionary of all the attributes that make up this configuration instance.
```

#### `T5Config.to_json_file(self, json_file_path: 'str | os.PathLike', use_diff: 'bool' = True)`

```text
Save this instance to a JSON file.

Args:
    json_file_path (`str` or `os.PathLike`):
        Path to the JSON file in which this configuration instance's parameters will be saved.
    use_diff (`bool`, *optional*, defaults to `True`):
        If set to `True`, only the difference between the config instance and the default `PreTrainedConfig()`
        is serialized to JSON file.
```

#### `T5Config.to_json_string(self, use_diff: 'bool' = True) -> 'str'`

```text
Serializes this instance to a JSON string.

Args:
    use_diff (`bool`, *optional*, defaults to `True`):
        If set to `True`, only the difference between the config instance and the default `PreTrainedConfig()`
        is serialized to JSON string.

Returns:
    `str`: String containing all the attributes that make up this configuration instance in JSON format.
```
- `torch_dtype` property
- `transformers_version` = NoneType

#### `T5Config.update(self, config_dict: 'dict[str, Any]')` (name used in intelkb)

```text
Updates attributes of this class with attributes from `config_dict`.

Args:
    config_dict (`dict[str, Any]`): Dictionary of attributes that should be updated for this class.
```

#### `T5Config.update_from_string(self, update_str: 'str')`

```text
Updates attributes of this class with attributes from `update_str`.

The expected format is ints, floats and strings as is, and for booleans use `true` or `false`. For example:
"n_embd=10,resid_pdrop=0.2,scale_attn_weights=false,summary_type=cls_index"

The keys to change have to already exist in the config object.

Args:
    update_str (`str`): String with attributes that should be updated for this class.
```
- `use_cache` = bool
- `use_return_dict` property

#### `T5Config.validate(self: ~T) -> None` (name used in intelkb)

```text
Run class validators on the instance.
```

#### `T5Config.validate_architecture(self)`

```text
Part of `@strict`-powered validation. Validates the architecture of the config.
```

#### `T5Config.validate_layer_type(self)`

```text
Check that `mlp_layer_types` and `layer_types` is correctly defined.
```

#### `T5Config.validate_output_attentions(self)`


#### `T5Config.validate_rope(self: 'PreTrainedConfig') -> None`

```text
Validate the RoPE config arguments, given a `"PreTrainedConfig"` object
```
- ... 2 more public members (see the source)

### `transformers.T5Config.from_pretrained` (function)

Defined as `transformers.configuration_utils.PreTrainedConfig.from_pretrained` in `transformers/configuration_utils.py:797`.

Signature: `from_pretrained(pretrained_model_name_or_path: 'str | os.PathLike', cache_dir: 'str | os.PathLike | None' = None, force_download: 'bool' = False, local_files_only: 'bool' = False, token: 'str | bool | None' = None, revision: 'str' = 'main', **kwargs) -> 'SpecificPreTrainedConfigType'`

```text
Instantiate a [`PreTrainedConfig`] (or a derived class) from a pretrained model configuration.

Args:
    pretrained_model_name_or_path (`str` or `os.PathLike`):
        This can be either:

        - a string, the *model id* of a pretrained model configuration hosted inside a model repo on
          huggingface.co.
        - a path to a *directory* containing a configuration file saved using the
          [`~PreTrainedConfig.save_pretrained`] method, e.g., `./my_model_directory/`.
        - a path to a saved configuration JSON *file*, e.g., `./my_model_directory/configuration.json`.
    cache_dir (`str` or `os.PathLike`, *optional*):
        Path to a directory in which a downloaded pretrained model configuration should be cached if the
        standard cache should not be used.
    force_download (`bool`, *optional*, defaults to `False`):
        Whether or not to force to (re-)download the configuration files and override the cached versions if
        they exist.
    proxies (`dict[str, str]`, *optional*):
        A dictionary of proxy servers to use by protocol or endpoint, e.g., `{'http': 'foo.bar:3128',
        'http://hostname': 'foo.bar:4012'}.` The proxies are used on each request.
    token (`str` or `bool`, *optional*):
        The token to use as HTTP bearer authorization for remote files. If `True`, or not specified, will use
        the token generated when running `hf auth login` (stored in `~/.huggingface`).
    revision (`str`, *optional*, defaults to `"main"`):
        The specific model version to use. It can be a branch name, a tag name, or a commit id, since we use a
        git-based system for storing models and other artifacts on huggingface.co, so `revision` can be any
        identifier allowed by git.

        <Tip>

        To test a pull request you made on the Hub, you can pass `revision="refs/pr/<pr_number>"`.

        </Tip>

    return_unused_kwargs (`bool`, *optional*, defaults to `False`):
        If `False`, then this function returns just the final configuration object.

        If `True`, then this functions returns a `Tuple(config, unused_kwargs)` where *unused_kwargs* is a
        dictionary consisting of the key/value pairs whose keys are not configuration attributes: i.e., the
        part of `kwargs` which has not been used to update `config` and is otherwise ignored.
    subfolder (`str`, *optional*, defaults to `""`):
        In case the relevant files are located inside a subfolder of the model repo on huggingface.co, you can
        specify the folder name here.
    kwargs (`dict[str, Any]`, *optional*):
        The values in kwargs of any keys which are configuration attributes will be used to override the loaded
        values. Behavior concerning key/value pairs whose keys are *not* configuration attributes is controlled
        by the `return_unused_kwargs` keyword parameter.

Returns:
    [`PreTrainedConfig`]: The configuration object instantiated from this pretrained model.

Examples:

'''python
# We can't instantiate directly the base class *PreTrainedConfig* so let's show the examples on a
# derived class: BertConfig
config = BertConfig.from_pretrained(
    "google-bert/bert-base-uncased"
)  # Download configuration from huggingface.co and cache.
config = BertConfig.from_pretrained(
    "./test/saved_model/"
)  # E.g. config (or model) was saved using *save_pretrained('./test/saved_model/')*
config = BertConfig.from_pretrained("./test/saved_model/my_configuration.json")
config = BertConfig.from_pretrained("google-bert/bert-base-uncased", output_attentions=True, foo=False)
assert config.output_attentions == True
config, unused_kwargs = BertConfig.from_pretrained(
    "google-bert/bert-base-uncased", output_attentions=True, foo=False, return_unused_kwargs=True
)
assert config.output_attentions == True
assert unused_kwargs == {"foo": False}
'''
```

### `transformers.T5ForTokenClassification` (class)

Defined as `transformers.models.t5.modeling_t5.T5ForTokenClassification` in `transformers/models/t5/modeling_t5.py:1285`.

Signature: `T5ForTokenClassification(config: transformers.models.t5.configuration_t5.T5Config)`

```text
The T5 transformer with a token classification head on top (a linear layer on top of the hidden-states
output) e.g. for Named-Entity-Recognition (NER) tasks.

This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the
library implements for all its model (such as downloading or saving, resizing the input embeddings, pruning heads
etc.)

This model is also a PyTorch [torch.nn.Module](https://pytorch.org/docs/stable/nn.html#torch.nn.Module) subclass.
Use it as a regular PyTorch Module and refer to the PyTorch documentation for all matter related to general usage
and behavior.

Parameters:
    config ([`T5Config`]):
        Model configuration class with all the parameters of the model. Initializing with a config file does not
        load the weights associated with the model, only the configuration. Check out the
        [`~PreTrainedModel.from_pretrained`] method to load the model weights.
```

Public members:

- `T_destination` = TypeVar

#### `T5ForTokenClassification.__init__(self, config: transformers.models.t5.configuration_t5.T5Config)` (name used in intelkb)

```text
Args:
config ([`T5Config`]):
    Model configuration class with all the parameters of the model. Initializing with a config file does not
    load the weights associated with the model, only the configuration. Check out the
    [`~PreTrainedModel.from_pretrained`] method to load the model weights.
```

#### `T5ForTokenClassification.activation_checkpointing_disable(self)`

```text
Deactivates activation checkpointing for the current model.
```

#### `T5ForTokenClassification.activation_checkpointing_enable(self, activation_checkpointing_kwargs=None, every_n_layers: int = 1, offload: bool = False)`

```text
Activates activation checkpointing for the current model.

We pass the `__call__` method of the modules instead of `forward` because `__call__` attaches all the hooks of
the module. https://discuss.pytorch.org/t/any-different-between-model-input-and-model-forward-input/3690/2

Args:
    every_n_layers (`int`, *optional*, defaults to 1):
        Checkpoint only every `every_n_layers`-th decoder layer, leaving the rest to keep their activations.
        `1` checkpoints every layer, which is the usual all-or-nothing behavior. Larger values trade memory
        back for speed, which is worth it whenever the memory freed by full checkpointing is going unused.
    offload (`bool`, *optional*, defaults to `False`):
        Hold the activations saved for the recompute in pinned host memory rather than on the accelerator.
        This frees `layers x sequence x hidden` bytes of device memory, which is what dominates at long
        sequence lengths, and costs a device-to-host copy in the forward and a host-to-device copy in the
        backward. Both copies run on the compute stream, so the step gets slower.
    activation_checkpointing_kwargs (dict, *optional*):
        Additional keyword arguments passed along to the `torch.utils.checkpoint.checkpoint` function.
```

#### `T5ForTokenClassification.active_adapters(self) -> list[str]`

```text
If you are not familiar with adapters and PEFT methods, we invite you to read more about them on the PEFT
official documentation: https://huggingface.co/docs/peft

Gets the current active adapters of the model. In case of multi-adapter inference (combining multiple adapters
for inference) returns the list of all active adapters so that users can deal with them accordingly.

For previous PEFT versions (that does not support multi-adapter inference), `module.active_adapter` will return
a single string.
```

#### `T5ForTokenClassification.add_adapter(self, adapter_config, adapter_name: str | None = None) -> None`

```text
If you are not familiar with adapters and PEFT methods, we invite you to read more about them on the PEFT
official documentation: https://huggingface.co/docs/peft

Adds a fresh new adapter to the current model for training purpose. If no adapter name is passed, a default
name is assigned to the adapter to follow the convention of PEFT library (in PEFT we use "default" as the
default adapter name).

Note that the newly added adapter is not automatically activated. To activate it, use `model.set_adapter`.

Args:
    adapter_config (`~peft.PeftConfig`):
        The configuration of the adapter to add, supported adapters are non-prompt learning methods (LoRA,
        IA³, etc.).
    adapter_name (`str`, *optional*, defaults to `"default"`):
        The name of the adapter to add. If no name is passed, a default name is assigned to the adapter.
```

#### `T5ForTokenClassification.add_model_tags(self, tags: list[str] | str) -> None`

```text
Add custom tags into the model that gets pushed to the Hugging Face Hub. Will
not overwrite existing tags in the model.

Args:
    tags (`Union[list[str], str]`):
        The desired tags to inject in the model

Examples:

'''python
from transformers import AutoModel

model = AutoModel.from_pretrained("google-bert/bert-base-cased")

model.add_model_tags(["custom", "custom-bert"])

# Push the model to your namespace with the name "my-custom-bert".
model.push_to_hub("my-custom-bert")
'''
```

#### `T5ForTokenClassification.add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`

```text
Add a child module to the current module.

The module can be accessed as an attribute using the given name.

Args:
    name (str): name of the child module. The child module can be
        accessed from this module using the given name
    module (Module): child module to be added to the module.
```

#### `T5ForTokenClassification.apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self` (name used in intelkb)

```text
Apply ``fn`` recursively to every submodule (as returned by ``.children()``) as well as self.

Typical use includes initializing the parameters of a model
(see also :ref:`nn-init-doc`).

Args:
    fn (:class:`Module` -> None): function to be applied to each submodule

Returns:
    Module: self

Example::

    >>> @torch.no_grad()
    >>> def init_weights(m):
    >>>     print(m)
    >>>     if type(m) is nn.Linear:
    >>>         m.weight.fill_(1.0)
    >>>         print(m.weight)
    >>> net = nn.Sequential(nn.Linear(2, 2), nn.Linear(2, 2))
    >>> net.apply(init_weights)
    Linear(in_features=2, out_features=2, bias=True)
    Parameter containing:
    tensor([[1., 1.],
            [1., 1.]], requires_grad=True)
    Linear(in_features=2, out_features=2, bias=True)
    Parameter containing:
    tensor([[1., 1.],
            [1., 1.]], requires_grad=True)
    Sequential(
      (0): Linear(in_features=2, out_features=2, bias=True)
      (1): Linear(in_features=2, out_features=2, bias=True)
    )
```

#### `T5ForTokenClassification.barrier_after_gathered_checkpoint_save(self, distributed_config: 'DistributedConfig | None') -> 'None'`

```text
Barrier so non-writer ranks wait for rank 0 to finish gathered checkpoint writes.
```
- `base_model` property: `torch.nn.Module`: The main body of the model.
- `base_model_prefix` = str

#### `T5ForTokenClassification.bfloat16(self) -> Self`

```text
Casts all floating point parameters and buffers to ``bfloat16`` datatype.

.. note::
    This method modifies the module in-place.

Returns:
    Module: self
```

#### `T5ForTokenClassification.buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`

```text
Return an iterator over module buffers.

Args:
    recurse (bool): if True, then yields buffers of this module
        and all submodules. Otherwise, yields only buffers that
        are direct members of this module.

Yields:
    torch.Tensor: module buffer

Example::

    >>> # xdoctest: +SKIP("undefined vars")
    >>> for buf in model.buffers():
    >>>     print(type(buf), buf.size())
    <class 'torch.Tensor'> (20L,)
    <class 'torch.Tensor'> (20L, 1L, 5L, 5L)
```
- `call_super_init` = bool

#### `T5ForTokenClassification.can_generate() -> bool`

```text
Returns whether this model can generate sequences with `.generate()`, from the `GenerationMixin`
or one with a similar interface.

Under the hood, on classes where this function returns True, some generation-specific changes are triggered:
for instance, the model instance will have a populated `generation_config` attribute.

Returns:
    `bool`: Whether this model can generate sequences with `.generate()`.
```
- `can_record_outputs` property: Maps output names (e.g., "attentions", "hidden_states")  to either:      - A module class (e.g., `LlamaDecoderLayer`), using default index conventions:          * index = 0 for a key that contains "hi

#### `T5ForTokenClassification.children(self) -> collections.abc.Iterator['Module']` (name used in intelkb)

```text
Return an iterator over immediate children modules.

Yields:
    Module: a child module
```

#### `T5ForTokenClassification.compile(self, *args, **kwargs) -> None` (name used in intelkb)

```text
Compile this Module's forward using :func:`torch.compile`.

This Module's `__call__` method is compiled and all arguments are passed as-is
to :func:`torch.compile`.

See :func:`torch.compile` for details on the arguments for this function.
```

#### `T5ForTokenClassification.config_class(transformers_version: 'str | None' = None, architectures: 'list[str] | None' = None, output_hidden_states: 'bool | None' = False, return_dict: 'bool | None' = True, dtype: 'str | torch.dtype | None' = None, chunk_size_feed_forward: 'int' = 0, id2label: 'dict[int, str] | dict[str, str] | None' = None, label2id: 'dict[str, int] | dict[str, str] | None' = None, problem_type: "Literal['regression', 'single_label_classification', 'multi_label_classification'] | None" = None, *, is_encoder_decoder: bool = True, vocab_size: int = 32128, d_model: int = 512, d_kv: int = 64, d_ff: int = 2048, num_layers: int = 6, num_decoder_layers: int | None = None, num_heads: int = 8, relative_attention_num_buckets: int = 32, relative_attention_max_distance: int = 128, dropout_rate: float | int = 0.1, layer_norm_epsilon: float = 1e-06, initializer_factor: float = 1.0, feed_forward_proj: str = 'relu', use_cache: bool = True, pad_token_id: int | None = 0, eos_token_id: int | list[int] | None = 1, classifier_dropout: float | int = 0.0, is_decoder: bool = False) -> None`

```text
This is the configuration class to store the configuration of a T5Model. It is used to instantiate a T5
model according to the specified arguments, defining the model architecture. Instantiating a configuration with the
defaults will yield a similar configuration to that of the [google-t5/t5-small](https://huggingface.co/google-t5/t5-small)

Configuration objects inherit from [`PreTrainedConfig`] and can be used to control the model outputs. Read the
documentation from [`PreTrainedConfig`] for more information.

Args:
    is_encoder_decoder (`bool`, *optional*, defaults to `True`):
        Whether the model is used as an encoder/decoder or not.
    vocab_size (`int`, *optional*, defaults to `32128`):
        Vocabulary size of the model. Defines the number of different tokens that can be represented by the `input_ids`.
    d_model (`int`, *optional*, defaults to `512`):
        Size of the encoder layers and the pooler layer.
    d_kv (`int`, *optional*, defaults to `64`):
        Size of the key, query, value projections per attention head. The `inner_dim` of the projection layer will
        be defined as `num_heads * d_kv`.
    d_ff (`int`, *optional*, defaults to `2048`):
        Dimension of the MLP representations.
    num_layers (`int`, *optional*, defaults to `6`):
        Number of hidden layers in the Transformer decoder.
    num_decoder_layers (`int`, *optional*):
        Number of hidden layers in the Transformer decoder. Will use the same value as `num_layers` if
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.cpu(self) -> Self`

```text
Move all model parameters and buffers to the CPU.

.. note::
    This method modifies the module in-place.

Returns:
    Module: self
```

#### `T5ForTokenClassification.cuda(self, device: int | torch.device | None = None) -> Self`

```text
Move all model parameters and buffers to the GPU.

This also makes associated parameters and buffers different objects. So
it should be called before constructing the optimizer if the module will
live on GPU while being optimized.

.. note::
    This method modifies the module in-place.

Args:
    device (int, optional): if specified, all parameters will be
        copied to that device

Returns:
    Module: self
```

#### `T5ForTokenClassification.delete_adapter(self, adapter_names: list[str] | str) -> None`

```text
Delete a PEFT adapter from the underlying model.

Args:
    adapter_names (`Union[list[str], str]`):
        The name(s) of the adapter(s) to delete.
```

#### `T5ForTokenClassification.dequantize(self, dtype=None)`

```text
Potentially dequantize the model in case it has been quantized by a quantization method that support
dequantization.
```
- `device` property: `torch.device`: The device on which the module is (assuming that all the module parameters are on the same device).

#### `T5ForTokenClassification.disable_adapters(self) -> None`

```text
If you are not familiar with adapters and PEFT methods, we invite you to read more about them on the PEFT
official documentation: https://huggingface.co/docs/peft

Disable all adapters that are attached to the model. This leads to inferring with the base model only.
```

#### `T5ForTokenClassification.disable_input_require_grads(self)`

```text
Removes the `_require_grads_hook`.
```

#### `T5ForTokenClassification.double(self) -> Self`

```text
Casts all floating point parameters and buffers to ``double`` datatype.

.. note::
    This method modifies the module in-place.

Returns:
    Module: self
```
- `dtype` property (name used in intelkb): `torch.dtype`: The dtype of the module (assuming that all the module parameters have the same dtype).
- `dummy_inputs` property: `dict[str, torch.Tensor]`: Dummy inputs to do a forward pass in the network.
- `dump_patches` = bool

#### `T5ForTokenClassification.enable_adapters(self) -> None`

```text
If you are not familiar with adapters and PEFT methods, we invite you to read more about them on the PEFT
official documentation: https://huggingface.co/docs/peft

Enable adapters that are attached to the model.
```

#### `T5ForTokenClassification.enable_input_require_grads(self)`

```text
Enables the gradients for the input embeddings. This is useful for fine-tuning adapter weights while keeping
the model weights fixed.
```

#### `T5ForTokenClassification.enable_peft_hotswap(self, target_rank: int = 128, check_compiled: Literal['error', 'warn', 'ignore'] = 'error') -> None`

```text
Enables the possibility to hotswap PEFT adapters with different ranks, or, if the model is compiled, without
triggering recompilation.

Right now, hotswapping is only supported for LoRA.

Calling this method is only required when hotswapping adapters and if the model is compiled or if the ranks of
the loaded adapters differ. If the ranks are all identical and the model is not compiled, hotswapping works
without calling this method first.

Args:
    target_rank (`int`, *optional*, defaults to `128`):
        The highest rank among all the adapters that will be loaded.
    check_compiled (`str`, *optional*, defaults to `"error"`):
        How to handle the case when the model is already compiled, which should generally be avoided. The
        options are:
          - "error" (default): raise an error
          - "warn": issue a warning
          - "ignore": do nothing
```
- `ep_plan` property: The full expert parallel plan for the model's modules, kept separate from `tp_plan`.

#### `T5ForTokenClassification.eval(self)` (name used in intelkb)

```text
Set the module in evaluation mode.

This has an effect only on certain modules. See the documentation of
particular modules for details of their behaviors in training/evaluation
mode, i.e. whether they are affected, e.g. :class:`Dropout`, :class:`BatchNorm`,
etc.

This is equivalent with :meth:`self.train(False) <torch.nn.Module.train>`.

See :ref:`locally-disable-grad-doc` for a comparison between
`.eval()` and several similar mechanisms that may be confused with it.

Returns:
    Module: self
```

#### `T5ForTokenClassification.extra_repr(self) -> str`

```text
Return the extra representation of the module.

To print customized extra information, you should re-implement
this method in your own modules. Both single-line and multi-line
strings are acceptable.
```

#### `T5ForTokenClassification.float(self, *args)`

```text
Casts all floating point parameters and buffers to ``float`` datatype.

.. note::
    This method modifies the module in-place.

Returns:
    Module: self
```

#### `T5ForTokenClassification.forward(self, input_ids: torch.Tensor | None = None, attention_mask: torch.Tensor | None = None, inputs_embeds: torch.Tensor | None = None, labels: torch.Tensor | None = None, **kwargs: Unpack[transformers.utils.generic.TransformersKwargs]) -> transformers.modeling_outputs.TokenClassifierOutput`

```text
The [`T5ForTokenClassification`] forward method, overrides the `__call__` special method.

<Tip>

Although the recipe for forward pass needs to be defined within this function, one should call the [`Module`]
instance afterwards instead of this since the former takes care of running the pre and post processing steps while
the latter silently ignores them.

</Tip>

Args:
    input_ids (`torch.LongTensor` of shape `(batch_size, sequence_length)`):
        Indices of input sequence tokens in the vocabulary. T5 is a model with relative position embeddings so you
        should be able to pad the inputs on both the right and the left.

        Indices can be obtained using [`AutoTokenizer`]. See [`PreTrainedTokenizer.encode`] and
        [`PreTrainedTokenizer.__call__`] for detail.

        [What are input IDs?](../glossary#input-ids)

        To know more on how to prepare `input_ids` for pretraining take a look a [T5 Training](./t5#training).
    attention_mask (`torch.Tensor` of shape `(batch_size, sequence_length)`, *optional*):
        Mask to avoid performing attention on padding token indices. Mask values selected in `[0, 1]`:

        - 1 for tokens that are **not masked**,
        - 0 for tokens that are **masked**.

        [What are attention masks?](../glossary#attention-mask)
    inputs_embeds (`torch.Tensor` of shape `(batch_size, sequence_length, hidden_size)`, *optional*):
        Optionally, instead of passing `input_ids` you can choose to directly pass an embedded
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.from_pretrained(pretrained_model_name_or_path: str | os.PathLike | None, *model_args, config: transformers.configuration_utils.PreTrainedConfig | str | os.PathLike | None = None, cache_dir: str | os.PathLike | None = None, ignore_mismatched_sizes: bool = False, force_download: bool = False, local_files_only: bool = False, token: str | bool | None = None, revision: str = 'main', use_safetensors: bool | None = None, weights_only: bool = True, fusion_config: dict[str, bool | dict[str, typing.Any]] | None = None, disable_mmap: bool | None = None, **kwargs) -> ~SpecificPreTrainedModelType` (name used in intelkb)

```text
Instantiate a pretrained pytorch model from a pre-trained model configuration.

The model is set in evaluation mode by default using `model.eval()` (Dropout modules are deactivated). To train
the model, you should first set it back in training mode with `model.train()`.

The warning *Weights from XXX not initialized from pretrained model* means that the weights of XXX do not come
pretrained with the rest of the model. It is up to you to train those weights with a downstream fine-tuning
task.

The warning *Weights from XXX not used in YYY* means that the layer XXX is not used by YYY, therefore those
weights are discarded.

Parameters:
    pretrained_model_name_or_path (`str` or `os.PathLike`, *optional*):
        Can be either:

            - A string, the *model id* of a pretrained model hosted inside a model repo on huggingface.co.
            - A path to a *directory* containing model weights saved using
              [`~PreTrainedModel.save_pretrained`], e.g., `./my_model_directory/`. Directories saved with
              `save_pretrained(..., distributed_checkpoint=True)` are detected and loaded with distributed
              checkpointing (DCP), preserving the model's current mesh and placements. This requires
              `torch>=2.7` and loads strictly: every model key must be present in the checkpoint.
            - `None` if you are both providing the configuration and state dictionary (resp. with keyword
              arguments `config` and `state_dict`).
    model_
... (docstring cut; full text in the package source or upstream/)
```
- `fsdp_plan` property
- `fsdp_size` property: Returns the model's FSDP sharding degree.

#### `T5ForTokenClassification.gather_sharded_state_dict_for_save(self, model_to_save, state_dict: 'dict', distributed_config: 'DistributedConfig | None', *, save_on_this_rank: 'bool' = True) -> 'dict'`

```text
Gather TP- or FSDP-sharded weights to full CPU tensors for checkpoint writing.
```

#### `T5ForTokenClassification.generation_config_class(**kwargs)`

```text
Class that holds a configuration for a generation task. A `generate` call supports the following generation methods
for text-decoder, text-to-text, speech-to-text, and vision-to-text models:

    - *greedy decoding* if `num_beams=1` and `do_sample=False`
    - *multinomial sampling* if `num_beams=1` and `do_sample=True`
    - *beam-search decoding* if `num_beams>1` and `do_sample=False`
    - *beam-search multinomial sampling* if `num_beams>1` and `do_sample=True`
    - *assisted decoding* if `assistant_model` or `prompt_lookup_num_tokens` is passed to `.generate()`

To learn more about decoding strategies refer to the [text generation strategies guide](../generation_strategies).

<Tip>

A large number of these flags control the logits or the stopping criteria of the generation. Make sure you check
the [generate-related classes](https://huggingface.co/docs/transformers/internal/generation_utils) for a full
description of the possible manipulations, as well as examples of their usage.

</Tip>

Note: the configuration fields that are still `None` will be overridden by `GenerationConfig._get_default_generation_params()`
during the generation loop. If you want to use different values for these fields, make sure to explicitly set them in the
generation config.

Args:
    > Parameters that control the length of the output

    max_length (`int`, *optional*):
        `max_new_tokens` is recommended for controlling how many tokens the model generates.
        `max_length` remains for
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.get_adapter_state_dict(self, adapter_name: str | None = None, state_dict: dict | None = None) -> dict`

```text
If you are not familiar with adapters and PEFT methods, we invite you to read more about them on the PEFT
official documentation: https://huggingface.co/docs/peft

Gets the adapter state dict that should only contain the weights tensors of the specified adapter_name adapter.
If no adapter_name is passed, the active adapter is used.

Args:
    adapter_name (`str`, *optional*):
        The name of the adapter to get the state dict from. If no name is passed, the active adapter is used.
    state_dict (nested dictionary of `torch.Tensor`, *optional*)
        The state dictionary of the model. Will default to `self.state_dict()`, but can be used if special
        precautions need to be taken when recovering the state dictionary of a model (like when using model
        parallelism).
```

#### `T5ForTokenClassification.get_buffer(self, target: str) -> torch.Tensor`

```text
Return the buffer given by ``target`` if it exists, otherwise throw an error.

See the docstring for ``get_submodule`` for a more detailed
explanation of this method's functionality as well as how to
correctly specify ``target``.

Args:
    target: The fully-qualified string name of the buffer
        to look for. (See ``get_submodule`` for how to specify a
        fully-qualified string.)

Returns:
    torch.Tensor: The buffer referenced by ``target``

Raises:
    AttributeError: If the target string references an invalid
        path or resolves to something that is not a
        buffer
```

#### `T5ForTokenClassification.get_compiled_call(self, compile_config: transformers.generation.configuration_utils.CompileConfig | None) -> collections.abc.Callable`

```text
Return a `torch.compile`'d version of `self.__call__`. This is useful to dynamically choose between
non-compiled/compiled `forward` during inference, especially to switch between prefill (where we don't
want to use compiled version to avoid recomputing the graph with new shapes) and iterative decoding
(where we want the speed-ups of compiled version with static shapes).
```

#### `T5ForTokenClassification.get_correct_attn_implementation(self, requested_attention: str | None, is_init_check: bool = False) -> str`


#### `T5ForTokenClassification.get_correct_experts_implementation(self, requested_experts: str | None) -> str`


#### `T5ForTokenClassification.get_decoder(self)`

```text
Best-effort lookup of the *decoder* module.

Order of attempts (covers ~85 % of current usages):

1. `self.decoder/self.language_model/self.text_model`
2. `self.base_model`                  (many wrappers store the decoder here)
3. `self.base_model.get_decoder()`    (nested wrappers)
4. fallback: raise for the few exotic models that need a bespoke rule
```

#### `T5ForTokenClassification.get_encoder(self, modality: str | None = None)`

```text
Best-effort lookup of the *encoder* module. If provided with `modality` argument,
it looks for a modality-specific encoder in multimodal models (e.g. "image_encoder")
By default the function returns model's text encoder if any, and otherwise returns `self`.

Possible `modality` values are "image", "video" and "audio".
```

#### `T5ForTokenClassification.get_expanded_tied_weights_keys(self, all_submodels: bool = False) -> dict`

```text
Return the expanded tied weight keys (in case they contain modules or regex patterns) for only the current
model, or recursively for all submodels if `all_submodels=True` (i.e. it will re-check the config values for all
submodels).

For almost all models, we only require to tie the embeddings, so the model has an internal property
`_tied_weights_keys = {"lm_head.weight": "model.embed_tokens.weight"}`. In this case, the mapping is already
"expanded", i.e. it already contains full parameters, and this function will simply return a copy of the property.
For more complex patterns, e.g. for `DFineForObjectDetection`, we have the following attribute
'''
_tied_weights_keys = {
    r"bbox_embed.(?![0])\d+": "bbox_embed.0",
    r"class_embed.(?![0])\d+": "class_embed.0",
    "model.decoder.class_embed": "class_embed",
    "model.decoder.bbox_embed": "bbox_embed",
}
'''
In this case, the function looks up all the model's parameters and buffers, and matches all the params,
returning the following:
'''
{
    'bbox_embed.1.layers.0.bias': 'bbox_embed.0.layers.0.bias',
    'bbox_embed.1.layers.0.weight': 'bbox_embed.0.layers.0.weight',
    'bbox_embed.1.layers.1.bias': 'bbox_embed.0.layers.1.bias',
    'bbox_embed.1.layers.1.weight': 'bbox_embed.0.layers.1.weight',
    'bbox_embed.1.layers.2.bias': 'bbox_embed.0.layers.2.bias',
    'bbox_embed.1.layers.2.weight': 'bbox_embed.0.layers.2.weight',
    'bbox_embed.2.layers.0.bias': 'bbox_embed.0.layers.0.bias',
    'bbox_embed.2.layers.0.weigh
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.get_experts_implementation(self) -> dict[str, str | None]`

```text
Return the experts implementation of this model and its submodels, as a `dict` in the form accepted by
`set_experts_implementation` (`""` for this model, and one entry per sub_config). This is the counterpart of
`set_experts_implementation`, e.g. to snapshot the current implementation and later restore it.
```

#### `T5ForTokenClassification.get_extra_state(self) -> Any`

```text
Return any extra state to include in the module's state_dict.

Implement this and a corresponding :func:`set_extra_state` for your module
if you need to store extra state. This function is called when building the
module's `state_dict()`.

Note that extra state should be picklable to ensure working serialization
of the state_dict. We only provide backwards compatibility guarantees
for serializing Tensors; other objects may break backwards compatibility if
their serialized pickled form changes.

Returns:
    object: Any extra state to store in the module's state_dict
```

#### `T5ForTokenClassification.get_init_context(dtype: torch.dtype, is_quantized: bool, _is_ds_init_called: bool, allow_all_kernels: bool | None)`


#### `T5ForTokenClassification.get_input_embeddings(self) -> torch.nn.modules.module.Module`

```text
Returns the model's input embeddings.

Returns:
    `nn.Module`: A torch module mapping vocabulary to hidden states.
```

#### `T5ForTokenClassification.get_memory_footprint(self, return_buffers=True)`

```text
Get the memory footprint of a model. This will return the memory footprint of the current model in bytes.
Useful to benchmark the memory footprint of the current model and design some tests. Solution inspired from the
PyTorch discussions: https://discuss.pytorch.org/t/gpu-memory-that-model-uses/56822/2

Arguments:
    return_buffers (`bool`, *optional*, defaults to `True`):
        Whether to return the size of the buffer tensors in the computation of the memory footprint. Buffers
        are tensors that do not require gradients and not registered as parameters. E.g. mean and std in batch
        norm layers. Please see: https://discuss.pytorch.org/t/what-pytorch-means-by-buffers/120266/2
```

#### `T5ForTokenClassification.get_output_embeddings(self)`


#### `T5ForTokenClassification.get_parameter(self, target: str) -> torch.nn.parameter.Parameter`

```text
Return the parameter given by ``target`` if it exists, otherwise throw an error.

See the docstring for ``get_submodule`` for a more detailed
explanation of this method's functionality as well as how to
correctly specify ``target``.

Args:
    target: The fully-qualified string name of the Parameter
        to look for. (See ``get_submodule`` for how to specify a
        fully-qualified string.)

Returns:
    torch.nn.Parameter: The Parameter referenced by ``target``

Raises:
    AttributeError: If the target string references an invalid
        path or resolves to something that is not an
        ``nn.Parameter``
```

#### `T5ForTokenClassification.get_parameter_or_buffer(self, target: str)`

```text
Return the parameter or buffer given by `target` if it exists, otherwise throw an error. This combines
`get_parameter()` and `get_buffer()` in a single handy function. If the target is an `_extra_state` attribute,
it will return the extra state provided by the module. Note that it only work if `target` is a leaf of the model.
```

#### `T5ForTokenClassification.get_position_embeddings(self) -> torch.nn.modules.sparse.Embedding | tuple[torch.nn.modules.sparse.Embedding]`


#### `T5ForTokenClassification.get_submodule(self, target: str) -> 'Module'`

```text
Return the submodule given by ``target`` if it exists, otherwise throw an error.

For example, let's say you have an ``nn.Module`` ``A`` that
looks like this:

.. code-block:: text

    A(
        (net_b): Module(
            (net_c): Module(
                (conv): Conv2d(16, 33, kernel_size=(3, 3), stride=(2, 2))
            )
            (linear): Linear(in_features=100, out_features=200, bias=True)
        )
    )

(The diagram shows an ``nn.Module`` ``A``. ``A`` which has a nested
submodule ``net_b``, which itself has two submodules ``net_c``
and ``linear``. ``net_c`` then has a submodule ``conv``.)

To check whether or not we have the ``linear`` submodule, we
would call ``get_submodule("net_b.linear")``. To check whether
we have the ``conv`` submodule, we would call
``get_submodule("net_b.net_c.conv")``.

The runtime of ``get_submodule`` is bounded by the degree
of module nesting in ``target``. A query against
``named_modules`` achieves the same result, but it is O(N) in
the number of transitive modules. So, for a simple check to see
if some submodule exists, ``get_submodule`` should always be
used.

Args:
    target: The fully-qualified string name of the submodule
        to look for. (See above example for how to specify a
        fully-qualified string.)

Returns:
    torch.nn.Module: The submodule referenced by ``target``

Raises:
    AttributeError: If at any point along the path resulting from
        the target string the (sub)path resolves to a non-existent
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.gradient_checkpointing_disable(self)`

```text
Deprecated alias of [`~PreTrainedModel.activation_checkpointing_disable`], will be removed in v6.
```

#### `T5ForTokenClassification.gradient_checkpointing_enable(self, gradient_checkpointing_kwargs=None, **kwargs)`

```text
Deprecated alias of [`~PreTrainedModel.activation_checkpointing_enable`], will be removed in v6.
```

#### `T5ForTokenClassification.half(self, *args)`

```text
Casts all floating point parameters and buffers to ``half`` datatype.

.. note::
    This method modifies the module in-place.

Returns:
    Module: self
```

#### `T5ForTokenClassification.init_parallel_plans(self) -> 'None'`

```text
Copy class-level plans onto the instance and merge config/children contributions.
```

#### `T5ForTokenClassification.init_weights(self)`

```text
Initialize and tie the weights if needed. If using a custom `PreTrainedModel`, you need to implement any
initialization logic in `_init_weights`.
```

#### `T5ForTokenClassification.initialize_weights(self)`

```text
This is equivalent to calling `self.apply(self._initialize_weights)`, but correctly handles composite models.
This function dynamically dispatches the correct `init_weights` function to the modules as we advance in the
module graph along the recursion. It can handle an arbitrary number of sub-models. Without it, every composite
model would have to recurse a second time on all sub-models explicitly in the outer-most `_init_weights`, which
is extremely error prone and inefficient.
```
- `input_modalities` = str

#### `T5ForTokenClassification.ipu(self, device: int | torch.device | None = None) -> Self`

```text
Move all model parameters and buffers to the IPU.

This also makes associated parameters and buffers different objects. So
it should be called before constructing the optimizer if the module will
live on IPU while being optimized.

.. note::
    This method modifies the module in-place.

Arguments:
    device (int, optional): if specified, all parameters will be
        copied to that device

Returns:
    Module: self
```
- `is_activation_checkpointing` property: Whether activation checkpointing is activated for this model or not.

#### `T5ForTokenClassification.is_backend_compatible()`


#### `T5ForTokenClassification.is_custom_code() -> bool`

```text
Return whether the current model is custom code, i.e. either code loaded from the hub, or defined in any user-specific
module/session.
```
- `is_distributed_loading_by_transformers` property: Whether `from_pretrained(distributed_config=...)` sharded the model at load time (each rank reads only its shard through `DtensorShardOperation`), rather than a wrapper such as Accelerate sharding it 
- `is_gradient_checkpointing` property: Deprecated alias of [`~PreTrainedModel.is_activation_checkpointing`], will be removed in v6.

#### `T5ForTokenClassification.is_remote_code() -> bool`

```text
Return whether the current model is custom code, i.e. code loaded from the hub, or class that we just registered
via `register_for_auto_class`.
```

#### `T5ForTokenClassification.load_adapter(self, peft_model_id: str | None = None, adapter_name: str | None = None, peft_config: dict[str, typing.Any] | None = None, adapter_state_dict: dict[str, 'torch.Tensor'] | None = None, low_cpu_mem_usage: bool = False, is_trainable: bool = False, hotswap: Union[bool, Literal['auto']] = 'auto', local_files_only: bool = False, adapter_kwargs: dict[str, typing.Any] | None = None, load_config: Optional[ForwardRef('LoadStateDictConfig')] = None, **kwargs) -> 'LoadStateDictInfo'`

```text
Load adapter weights from file or remote Hub folder. If you are not familiar with adapters and PEFT methods, we
invite you to read more about them on PEFT official documentation: https://huggingface.co/docs/peft

Requires PEFT to be installed as a backend to load the adapter weights.

Args:
    peft_model_id (`str`, *optional*):
        The identifier of the model to look for on the Hub, or a local path to the saved adapter config file
        and adapter weights.
    adapter_name (`str`, *optional*):
        The adapter name to use. If not set, will use the name "default".
    load_config (`LoadStateDictConfig`, *optional*):
        A load configuration to reuse when pulling adapter weights, typically from `from_pretrained`.
    kwargs (`dict[str, Any]`, *optional*):
        Additional `LoadStateDictConfig` fields passed as keyword arguments.
    peft_config (`dict[str, Any]`, *optional*):
        The configuration of the adapter to add, supported adapters are all non-prompt learning configs (LoRA,
        IA³, etc). This argument is used in case users directly pass PEFT state dicts.
    adapter_state_dict (`dict[str, torch.Tensor]`, *optional*):
        The state dict of the adapter to load. This argument is used in case users directly pass PEFT state
        dicts.
    low_cpu_mem_usage (`bool`, *optional*, defaults to `False`):
        Reduce memory usage while loading the PEFT adapter. This should also speed up the loading process.
    is_trainable (`bool`, *optional*, d
... (docstring cut; full text in the package source or upstream/)
```

#### `T5ForTokenClassification.load_state_dict(self, state_dict: collections.abc.Mapping[str, typing.Any], strict: bool = True, assign: bool = False)` (name used in intelkb)

```text
Copy parameters and buffers from :attr:`state_dict` into this module and its descendants.

If :attr:`strict` is ``True``, then
the keys of :attr:`state_dict` must exactly match the keys returned
by this module's :meth:`~torch.nn.Module.state_dict` function.

.. warning::
    If :attr:`assign` is ``True`` the optimizer must be created after
    the call to :attr:`load_state_dict` unless
    :func:`~torch.__future__.get_swap_module_params_on_conversion` is ``True``.

Args:
    state_dict (dict): a dict containing parameters and
        persistent buffers.
    strict (bool, optional): whether to strictly enforce that the keys
        in :attr:`state_dict` match the keys returned by this module's
        :meth:`~torch.nn.Module.state_dict` function. Default: ``True``
    assign (bool, optional): When set to ``False``, the properties of the tensors
        in the current module are preserved whereas setting it to ``True`` preserves
        properties of the Tensors in the state dict. The only
        exception is the ``requires_grad`` field of :class:`~torch.nn.Parameter`
        for which the value from the module is preserved. Default: ``False``

Returns:
    ``NamedTuple`` with ``missing_keys`` and ``unexpected_keys`` fields:
        * ``missing_keys`` is a list of str containing any keys that are expected
            by this module but missing from the provided ``state_dict``.
        * ``unexpected_keys`` is a list of str containing the keys that are not
            expected
... (docstring cut; full text in the package source or upstream/)
```
- `loss_function` property
- `main_input_name` = str
- ... 63 more public members (see the source)


## Related classes (returned by the names above)

### `transformers.tokenization_utils_tokenizers.TokenizersBackend` (class)

Source: `transformers/tokenization_utils_tokenizers.py:86`.

Signature: `TokenizersBackend(*args, **kwargs)`

```text
Base class for all fast tokenizers (wrapping HuggingFace tokenizers library).

Inherits from [`~tokenization_utils_base.PreTrainedTokenizerBase`].

Handles all the shared methods for tokenization and special tokens, as well as methods for
downloading/caching/loading pretrained tokenizers, as well as adding tokens to the vocabulary.

This class also contains the added tokens in a unified way on top of all tokenizers so we don't have to handle the
specific vocabulary augmentation methods of the various underlying dictionary structures (BPE, sentencepiece...).

Class attributes (overridden by derived classes)

    - **vocab_files_names** (`dict[str, str]`) -- A dictionary with, as keys, the `__init__` keyword name of each
      vocabulary file required by the model, and as associated values, the filename for saving the associated file
      (string).
    - **pretrained_vocab_files_map** (`dict[str, dict[str, str]]`) -- A dictionary of dictionaries, with the
      high-level keys being the `__init__` keyword name of each vocabulary file required by the model, the
      low-level being the `short-cut-names` of the pretrained models with, as associated values, the `url` to the
      associated pretrained vocabulary file.
    - **model_input_names** (`list[str]`) -- A list of inputs expected in the forward pass of the model.
    - **padding_side** (`str`) -- The default value for the side on which the model should have padding applied.
      Should be `'right'` or `'left'`.
    - **truncation_side** (`str`) -- The default value for the side on which the model should have truncation
      applied. Should be `'right'` or `'left'`.

Args:
    model_max_length (`int`, *optional*):
        The maximum length (in number of tokens) for the inputs to the transformer model. When the tokenizer is
        loaded with [`~tokenization_utils_base.PreTrainedTokenizerBase.from_pretrained`], this will be set to the
        value stored for the associated model in `max_model_input_sizes` (see above). If no value is provided, will
        default to VERY_LARGE_INTEGER (`int(1e30)`).
    padding_side (`str`, *optional*):
        The side on which the model should have padding applied. Should be selected between ['right', 'left'].
        Default value is picked from the class attribute of the same name.
    truncation_side (`str`, *optional*):
        The side on which the model should have truncation applied. Should be selected between ['right', 'left'].
        Default value is picked from the class attribute of the same name.
    chat_template (`str`, *optional*):
        A Jinja template string that will be used to format lists of chat messages. See
        https://huggingface.co/docs/transformers/chat_templating for a full description.
    model_input_names (`list[string]`, *optional*):
        The list of inputs accepted by the forward pass of the model (like `"token_type_ids"` or
        `"attention_mask"`). Default value is picked from the class attribute of the same name.
    bos_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token representing the beginning of a sentence.
    eos_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token representing the end of a sentence.
    unk_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token representing an out-of-vocabulary token.
    sep_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token separating two different sentences in the same input (used by BERT for instance).
    pad_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token used to make arrays of tokens the same size for batching purpose. Will then be ignored by
        attention mechanisms or loss computation.
    cls_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token representing the class of the input (used by BERT for instance).
    mask_token (`str` or `tokenizers.AddedToken`, *optional*):
        A special token representing a masked token (used by masked-language modeling pretraining objectives, like
        BERT). Will be associated to `self.mask_token` and `self.mask_token_id`.
    extra_special_tokens (list of `str` or `tokenizers.AddedToken`, *optional*):
        A list of extra model-specific special tokens. Add them here to ensure they are skipped when decoding with
        `skip_special_tokens` is set to True. If they are not part of the vocabulary, they will be added at the end
        of the vocabulary.
    split_special_tokens (`bool`, *optional*, defaults to `False`):
        Whether or not the special tokens should be split during the tokenization process. Passing will affect the
        internal state of the tokenizer. The default behavior is to not split special tokens. This means that if
        `<s>` is the `bos_token`, then `tokenizer.tokenize("<s>") = ['<s>`]. Otherwise, if
        `split_special_tokens=True`, then `tokenizer.tokenize("<s>")` will be give `['<','s', '>']`.

    tokenizer_object ([`tokenizers.Tokenizer`]):
        A [`tokenizers.Tokenizer`] object from 🤗 tokenizers to instantiate from. See [Using tokenizers from 🤗
        tokenizers](../fast_tokenizers) for more information.
    tokenizer_file ([`str`]):
        A path to a local JSON file representing a previously serialized [`tokenizers.Tokenizer`] object from 🤗
        tokenizers.
```

Public members:

- `SPECIAL_TOKENS_ATTRIBUTES` = list

#### `TokenizersBackend.__init__(self, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `add_bos_token` property
- `add_eos_token` property

#### `TokenizersBackend.add_special_tokens(self, special_tokens_dict: 'dict[str, str | AddedToken | Sequence[str | AddedToken]]', replace_extra_special_tokens=True) -> 'int'`

```text
Add a dictionary of special tokens (eos, pad, cls, etc.) to the encoder and link them to class attributes. If
special tokens are NOT in the vocabulary, they are added to it (indexed starting from the last index of the
current vocabulary).

When adding new tokens to the vocabulary, you should make sure to also resize the token embedding matrix of the
model so that its embedding matrix matches the tokenizer.

In order to do that, please use the [`~PreTrainedModel.resize_token_embeddings`] method.

Using `add_special_tokens` will ensure your special tokens can be used in several ways:

- Special tokens can be skipped when decoding using `skip_special_tokens = True`.
- Special tokens are carefully handled by the tokenizer (they are never split), similar to `AddedTokens`.
- You can easily refer to special tokens using tokenizer class attributes like `tokenizer.cls_token`. This
  makes it easy to develop model-agnostic training and fine-tuning scripts.

When possible, special tokens are already registered for provided pretrained models (for instance
[`BertTokenizer`] `cls_token` is already registered to be `'[CLS]'` and XLM's one is also registered to be
`'</s>'`).

Args:
    special_tokens_dict (dictionary *str* to *str*, `tokenizers.AddedToken`, or `Sequence[Union[str, AddedToken]]`):
        Keys should be in the list of predefined special attributes: [`bos_token`, `eos_token`, `unk_token`,
        `sep_token`, `pad_token`, `cls_token`, `mask_token`, `extra_special_tokens`].
... (docstring cut; full text in the package source or upstream/)
```

#### `TokenizersBackend.add_tokens(self, new_tokens: 'str | AddedToken | Sequence[str | AddedToken]', special_tokens: 'bool' = False) -> 'int'`

```text
#TODO remove this from here! PreTrainedTokenizerBase should be agnostic of AddedToken.

Add a list of new tokens. If the new tokens are not in the vocabulary, they are added to the end. Added tokens and
tokens from the vocabulary of the tokenization algorithm are therefore not treated in the same way.

Args:
    new_tokens (`str`, `tokenizers.AddedToken` or a sequence of *str* or `tokenizers.AddedToken`):
        Tokens are only added if they are not already in the vocabulary. `tokenizers.AddedToken` wraps a string
        token to let you personalize its behavior: whether this token should only match against a single word,
        whether this token should strip all potential whitespaces on the left side, whether this token should
        strip all potential whitespaces on the right side, etc.
    special_tokens (`bool`, *optional*, defaults to `False`):
        Specifies if the token is special. This mostly changes the normalization behavior
        See details for `tokenizers.AddedToken` in HuggingFace tokenizers library.

Returns:
    `int`: Number of tokens added to the vocabulary.

<Tip>

Fast tokenizers with a `Metaspace` pre-tokenizer using `prepend_scheme="always"` (e.g. NLLB) prepend `"▁"` to the
text that follows an added token. After `tokenizer.add_tokens(["abcd"])`, `"abcdgym"` is tokenized as
`["abcd", "▁gym"]` and decodes to `"abcd gym"`. If added tokens can appear inside words, switch the pre-tokenizer
to `prepend_scheme="first"` so only the start of the input
... (docstring cut; full text in the package source or upstream/)
```
- `added_tokens_decoder` property: Returns the added tokens in the vocabulary as a dictionary of index to AddedToken.
- `added_tokens_encoder` property: Returns the sorted mapping from string to index. The added tokens encoder is cached for performance optimisation in `self._added_tokens_encoder` for the slow tokenizers.
- `all_special_ids` property: `list[int]`: List the ids of the special tokens(`'<unk>'`, `'<cls>'`, etc.) mapped to class attributes.
- `all_special_tokens` property: `list[str]`: A list of all unique special tokens (named + extra) as strings.

#### `TokenizersBackend.apply_chat_template(self, conversation: 'list[dict[str, str]] | list[list[dict[str, str]]]', tools: 'list[dict | Callable] | None' = None, documents: 'list[dict[str, str]] | None' = None, chat_template: 'str | None' = None, add_generation_prompt: 'bool' = False, continue_final_message: 'bool | str' = False, tokenize: 'bool' = True, sanitize_control_tokens: 'bool' = False, padding: 'bool | str | PaddingStrategy' = False, truncation: 'bool' = False, max_length: 'int | None' = None, return_tensors: 'str | TensorType | None' = None, return_dict: 'bool' = True, return_assistant_tokens_mask: 'bool' = False, tokenizer_kwargs: 'dict[str, Any] | None' = None, **kwargs) -> 'str | list[int] | list[str] | list[list[int]] | BatchEncoding'`

```text
Converts a list of dictionaries with `"role"` and `"content"` keys to a list of token
ids. This method is intended for use with chat models, and will read the tokenizer's chat_template attribute to
determine the format and control tokens to use when converting.

Args:
    conversation (Union[list[dict[str, str]], list[list[dict[str, str]]]]): A list of dicts
        with "role" and "content" keys, representing the chat history so far.
    tools (`list[Union[Dict, Callable]]`, *optional*):
        A list of tools (callable functions) that will be accessible to the model. If the template does not
        support function calling, this argument will have no effect. Each tool should be passed as a JSON Schema,
        giving the name, description and argument types for the tool. See our
        [tool use guide](https://huggingface.co/docs/transformers/en/chat_extras#passing-tools)
        for more information.
    documents (`list[dict[str, str]]`, *optional*):
        A list of dicts representing documents that will be accessible to the model if it is performing RAG
        (retrieval-augmented generation). If the template does not support RAG, this argument will have no
        effect. We recommend that each document should be a dict containing "title" and "text" keys.
    chat_template (`str`, *optional*):
        A Jinja template to use for this conversion. It is usually not necessary to pass anything to this
        argument, as the model's template will be used by default.
... (docstring cut; full text in the package source or upstream/)
```
- `backend_tokenizer` property: `tokenizers.implementations.BaseTokenizer`: The Rust tokenizer used as a backend.

#### `TokenizersBackend.batch_decode(self, sequences: 'list[int] | list[list[int]] | np.ndarray | torch.Tensor', skip_special_tokens: 'bool' = False, clean_up_tokenization_spaces: 'bool | None' = None, **kwargs) -> 'list[str]'`

```text
Convert a list of lists of token ids into a list of strings by calling decode.

This method is provided for backwards compatibility. The `decode` method now handles batched input natively,
so you can use `decode` directly instead of `batch_decode`.

Args:
    sequences (`Union[list[int], list[list[int]], np.ndarray, torch.Tensor]`):
        List of tokenized input ids. Can be obtained using the `__call__` method.
    skip_special_tokens (`bool`, *optional*, defaults to `False`):
        Whether or not to remove special tokens in the decoding.
    clean_up_tokenization_spaces (`bool`, *optional*):
        Whether or not to clean up the tokenization spaces. If `None`, will default to
        `self.clean_up_tokenization_spaces`.
    kwargs (additional keyword arguments, *optional*):
        Will be passed to the underlying model specific decode method.

Returns:
    `list[str]`: The list of decoded sentences.
```
- `can_save_slow_tokenizer` property: `bool`: Whether or not the slow tokenizer can be saved. For a sentencepiece based slow tokenizer, this can only be `True` if the original `"sentencepiece.model"` was not deleted.

#### `TokenizersBackend.clean_up_tokenization(self, text: 'str') -> 'str'`

```text
Clean up tokenization spaces in a given text.
This method is mostly for remote code support.
```

#### `TokenizersBackend.convert_added_tokens(obj: 'AddedToken | Any', save=False, add_type_field=True)`


#### `TokenizersBackend.convert_ids_to_tokens(self, ids: int | list[int], skip_special_tokens: bool = False) -> str | list[str]`

```text
Converts a single index or a sequence of indices in a token or a sequence of tokens, using the vocabulary and
added tokens.

Args:
    ids (`int` or `list[int]`):
        The token id (or token ids) to convert to tokens.
    skip_special_tokens (`bool`, *optional*, defaults to `False`):
        Whether or not to remove special tokens in the decoding.

Returns:
    `str` or `list[str]`: The decoded token(s).
```

#### `TokenizersBackend.convert_to_native_format(trust_remote_code=False, **kwargs)`

```text
Build a `tokenizers.Tokenizer` backend from the available serialization files (tokenizer.json, sentencepiece
models, tekken.json, vocab/merges).
```

#### `TokenizersBackend.convert_tokens_to_ids(self, tokens: 'str | list[str]') -> 'int | list[int]'`

```text
Converts a token string (or a sequence of tokens) in a single integer id (or a sequence of ids), using the
vocabulary.

Args:
    tokens (`str` or `list[str]`): One or several token(s) to convert to token id(s).

Returns:
    `int` or `list[int]`: The token id or list of token ids.
```

#### `TokenizersBackend.convert_tokens_to_string(self, tokens: list[str]) -> str`

```text
Converts a sequence of tokens in a single string. The most simple way to do it is `" ".join(tokens)` but we
often want to remove sub-word tokenization artifacts at the same time.

Args:
    tokens (`list[str]`): The token to join in a string.

Returns:
    `str`: The joined tokens.
```

#### `TokenizersBackend.decode(self, token_ids: 'int | list[int] | list[list[int]] | np.ndarray | torch.Tensor', skip_special_tokens: 'bool' = False, **kwargs) -> 'str | list[str]'` (name used in intelkb)

```text
Converts a sequence of ids into a string, or a list of sequences into a list of strings,
using the tokenizer and vocabulary with options to remove special tokens and clean up
tokenization spaces.

Similar to doing `self.convert_tokens_to_string(self.convert_ids_to_tokens(token_ids))`.

Args:
    token_ids (`Union[int, list[int], list[list[int]], np.ndarray, torch.Tensor]`):
        A single sequence or a batch (list of sequences) of tokenized input ids. Can be obtained using the
        `__call__` method.
    skip_special_tokens (`bool`, *optional*, defaults to `False`):
        Whether or not to remove special tokens in the decoding.
    kwargs (additional keyword arguments, *optional*):
        Will be passed to the underlying model specific decode method.

Returns:
    `Union[str, list[str]]`: The decoded string for a single sequence, or a list of decoded strings for a
    batch of sequences.
```
- `decoder` property: `tokenizers.decoders.Decoder`: The Rust decoder for this tokenizer.

#### `TokenizersBackend.encode(self, text: 'TextInput | PreTokenizedInput | EncodedInput', text_pair: 'TextInput | PreTokenizedInput | EncodedInput | None' = None, add_special_tokens: 'bool' = True, padding: 'bool | str | PaddingStrategy' = False, truncation: 'bool | str | TruncationStrategy | None' = None, max_length: 'int | None' = None, stride: 'int' = 0, padding_side: 'str | None' = None, return_tensors: 'str | TensorType | None' = None, **kwargs) -> 'list[int]'` (name used in intelkb)

```text
Converts a string to a sequence of ids (integer), using the tokenizer and vocabulary.

Same as doing `self.convert_tokens_to_ids(self.tokenize(text))`.

Args:
    text (`str`, `list[str]` or `list[int]`):
        The first sequence to be encoded. This can be a string, a list of strings (tokenized string using the
        `tokenize` method) or a list of integers (tokenized string ids using the `convert_tokens_to_ids`
        method).
    text_pair (`str`, `list[str]` or `list[int]`, *optional*):
        Optional second sequence to be encoded. This can be a string, a list of strings (tokenized string using
        the `tokenize` method) or a list of integers (tokenized string ids using the `convert_tokens_to_ids`
        method).

    add_special_tokens (`bool`, *optional*, defaults to `True`):
        Whether or not to add special tokens when encoding the sequences. This will use the underlying
        `PretrainedTokenizerBase.build_inputs_with_special_tokens` function, which defines which tokens are
        automatically added to the input ids. This is useful if you want to add `bos` or `eos` tokens
        automatically.
    padding (`bool`, `str` or [`~utils.PaddingStrategy`], *optional*, defaults to `False`):
        Activates and controls padding. Accepts the following values:

        - `True` or `'longest'`: Pad to the longest sequence in the batch (or no padding if only a single
          sequence is provided).
        - `'max_length'`: Pad to a maximum length specifie
... (docstring cut; full text in the package source or upstream/)
```

#### `TokenizersBackend.encode_message_with_chat_template(self, message: 'dict[str, str]', conversation_history: 'list[dict[str, str]] | None' = None, **kwargs) -> 'list[int]'`

```text
Tokenize a single message. This method is a convenience wrapper around `apply_chat_template` that allows you
to tokenize messages one by one. This is useful for things like token-by-token streaming.
This method is not guaranteed to be perfect. For some models, it may be impossible to robustly tokenize
single messages. For example, if the chat template adds tokens after each message, but also has a prefix that
is added to the entire chat, it will be impossible to distinguish a chat-start-token from a message-start-token.
In these cases, this method will do its best to find the correct tokenization, but it may not be perfect.
**Note:** This method does not support `add_generation_prompt`. If you want to add a generation prompt,
you should do it separately after tokenizing the conversation.
Args:
    message (`dict`):
        A dictionary with "role" and "content" keys, representing the message to tokenize.
    conversation_history (`list[dict]`, *optional*):
        A list of dicts with "role" and "content" keys, representing the chat history so far. If you are
        tokenizing messages one by one, you should pass the previous messages in the conversation here.
    **kwargs:
        Additional kwargs to pass to the `apply_chat_template` method.
Returns:
    `list[int]`: A list of token ids representing the tokenized message.
```

#### `TokenizersBackend.from_pretrained(pretrained_model_name_or_path: 'str | os.PathLike', *init_inputs, cache_dir: 'str | os.PathLike | None' = None, force_download: 'bool' = False, local_files_only: 'bool' = False, token: 'str | bool | None' = None, revision: 'str' = 'main', trust_remote_code=False, **kwargs)` (name used in intelkb)

```text
Instantiate a [`~tokenization_utils_base.PreTrainedTokenizerBase`] (or a derived class) from a predefined
tokenizer.

Args:
    pretrained_model_name_or_path (`str` or `os.PathLike`):
        Can be either:

        - A string, the *model id* of a predefined tokenizer hosted inside a model repo on huggingface.co.
        - A path to a *directory* containing vocabulary files required by the tokenizer, for instance saved
          using the [`~tokenization_utils_base.PreTrainedTokenizerBase.save_pretrained`] method, e.g.,
          `./my_model_directory/`.
        - (**Deprecated**, not applicable to all derived classes) a path to a single saved vocabulary
          file (if and only if the tokenizer only requires a single vocabulary file like Bert or XLNet), e.g.,
          `./my_model_directory/vocab.txt`.
    cache_dir (`str` or `os.PathLike`, *optional*):
        Path to a directory in which a downloaded predefined tokenizer vocabulary files should be cached if the
        standard cache should not be used.
    force_download (`bool`, *optional*, defaults to `False`):
        Whether or not to force the (re-)download the vocabulary files and override the cached versions if they
        exist.
    proxies (`dict[str, str]`, *optional*):
        A dictionary of proxy servers to use by protocol or endpoint, e.g., `{'http': 'foo.bar:3128',
        'http://hostname': 'foo.bar:4012'}`. The proxies are used on each request.
    token (`str` or *bool*, *optional*):
        The toke
... (docstring cut; full text in the package source or upstream/)
```

#### `TokenizersBackend.get_added_vocab(self) -> dict[str, int]`

```text
Returns the added tokens in the vocabulary as a dictionary of token to index.

Returns:
    `dict[str, int]`: The added tokens.
```

#### `TokenizersBackend.get_chat_template(self, chat_template: 'str | None' = None, tools: 'list[dict] | None' = None) -> 'str'`

```text
Retrieve the chat template string used for tokenizing chat messages. This template is used
internally by the `apply_chat_template` method and can also be used externally to retrieve the model's chat
template for better generation tracking.

Args:
    chat_template (`str`, *optional*):
        A Jinja template or the name of a template to use for this conversion.
        It is usually not necessary to pass anything to this argument,
        as the model's template will be used by default.
    tools (`list[Dict]`, *optional*):
        A list of tools (callable functions) that will be accessible to the model. If the template does not
        support function calling, this argument will have no effect. Each tool should be passed as a JSON Schema,
        giving the name, description and argument types for the tool. See our
        [chat templating guide](https://huggingface.co/docs/transformers/main/en/chat_templating#automated-function-conversion-for-tool-use)
        for more information.

Returns:
    `str`: The chat template string.
```

#### `TokenizersBackend.get_response_parser(self, response_template: 'dict | None' = None, *, prefix: 'str | list[int] | np.ndarray | torch.Tensor | None' = None, tools: 'list[dict | Callable] | None' = None)`

```text
Return a stateful [`~utils.chat_parsing.ResponseParser`] for incrementally
parsing a streamed response. Uses the tokenizer's `response_template` attribute unless
overridden.

`prefix` (a string, list of token ids, or 1D tensor) is required: the stream is initialized in
the state implied by the chat-prompt context (right-truncated past the spec's `start_anchor`), so
generated chunks fed via `stream.feed()` are classified correctly even when the chat template
emitted assistant-turn content (e.g., `<think>\n`) that the model continues from. Omitting it
raises; if the stream truly starts from a clean assistant turn, pass `prefix=""` to opt out.

`tools` (`list[Union[Dict, Callable]]`, *optional*): tools available to the model, in the
same format as `apply_chat_template` accepts. When set, tool-call arguments are cast using
the calling tool's JSON schema as each region closes, so streaming `region_close` events
carry typed arguments.
```

#### `TokenizersBackend.get_special_tokens_mask(self, token_ids_0: 'list[int]', token_ids_1: 'list[int] | None' = None, already_has_special_tokens: 'bool' = False) -> 'list[int]'`

```text
Retrieve sequence ids from a token list that has no special tokens added.

For fast tokenizers, data collators call this with `already_has_special_tokens=True` to build a mask over an
already-formatted sequence. In that case, we compute the mask by checking membership in `all_special_ids`.

Args:
    token_ids_0: List of IDs for the (possibly already formatted) sequence.
    token_ids_1: Unused when `already_has_special_tokens=True`. Must be None in that case.
    already_has_special_tokens: Whether the sequence is already formatted with special tokens.

Returns:
    A list of integers in the range [0, 1]: 1 for a special token, 0 for a sequence token.
```

#### `TokenizersBackend.get_vocab(self) -> dict[str, int]`

```text
Returns the vocabulary as a dictionary of token to index.

`tokenizer.get_vocab()[token]` is equivalent to `tokenizer.convert_tokens_to_ids(token)` when `token` is in the
vocab.

Returns:
    `dict[str, int]`: The vocabulary.
```
- `is_fast` property
- `max_len_sentences_pair` property: `int`: The maximum combined length of a pair of sentences that can be fed to the model.
- `max_len_single_sentence` property: `int`: The maximum length of a sentence that can be fed to the model.
- `model` = NoneType (name used in intelkb)
- `model_input_names` = list

#### `TokenizersBackend.num_special_tokens_to_add(self, pair: bool = False) -> int`

```text
Returns the number of added tokens when encoding a sequence with special tokens.

<Tip>

This encodes a dummy input and checks the number of added tokens, and is therefore not efficient. Do not put
this inside your training loop.

</Tip>

Args:
    pair (`bool`, *optional*, defaults to `False`):
        Whether the number of added tokens should be computed in the case of a sequence pair or a single
        sequence.

Returns:
    `int`: Number of special tokens added to sequences.
```

#### `TokenizersBackend.pad(self, encoded_inputs: 'BatchEncoding | list[BatchEncoding] | dict[str, EncodedInput] | dict[str, list[EncodedInput]] | list[dict[str, EncodedInput]]', padding: 'bool | str | PaddingStrategy' = True, max_length: 'int | None' = None, pad_to_multiple_of: 'int | None' = None, padding_side: 'str | None' = None, return_attention_mask: 'bool | None' = None, return_tensors: 'str | TensorType | None' = None, verbose: 'bool' = True) -> 'BatchEncoding'`

```text
Pad a single encoded input or a batch of encoded inputs up to predefined length or to the max sequence length
in the batch.

Padding side (left/right) padding token ids are defined at the tokenizer level (with `self.padding_side`,
`self.pad_token_id` and `self.pad_token_type_id`).

Please note that with a fast tokenizer, using the `__call__` method is faster than using a method to encode the
text followed by a call to the `pad` method to get a padded encoding.

<Tip>

If the `encoded_inputs` passed are dictionary of numpy arrays, or PyTorch tensors, the
result will use the same type unless you provide a different tensor type with `return_tensors`. In the case of
PyTorch tensors, you will lose the specific device of your tensors however.

</Tip>

Args:
    encoded_inputs ([`BatchEncoding`], list of [`BatchEncoding`], `dict[str, list[int]]`, `dict[str, list[list[int]]` or `list[dict[str, list[int]]]`):
        Tokenized inputs. Can represent one input ([`BatchEncoding`] or `dict[str, list[int]]`) or a batch of
        tokenized inputs (list of [`BatchEncoding`], *dict[str, list[list[int]]]* or *list[dict[str,
        list[int]]]*) so you can use this method during preprocessing as well as in a PyTorch Dataloader
        collate function.

        Instead of `list[int]` you can have tensors (numpy arrays, or PyTorch tensors), see
        the note above for the return type.
    padding (`bool`, `str` or [`~utils.PaddingStrategy`], *optional*, defaults to `True`):
         Select
... (docstring cut; full text in the package source or upstream/)
```
- `pad_token_type_id` property
- `padding_side` = str

#### `TokenizersBackend.parse_response(self, response: 'str | list[int] | list[str] | list[list[int]] | np.ndarray | torch.Tensor', schema: 'dict | None' = None, *, prefix: 'str | list[int] | list[str] | list[list[int]] | np.ndarray | torch.Tensor | None' = None, tools: 'list[dict | Callable] | None' = None)`

```text
Converts an output string created by generating text from a model into a parsed message dictionary.
This method is intended for use with chat models, and will read the tokenizer's `response_template`
attribute to control parsing, unless a `schema` argument is passed directly.

Accepts either a single sequence or a batch. A single sequence (a string, or a 1D sequence of token
ids) returns a single parsed message `dict`; a batch (a list of strings, a list of token-id sequences,
or a 2D tensor / array) returns a `list` of parsed message dicts, one per item.

Args:
    response (`str`, token ids, 1D/2D tensor, or a list of these):
        The output generated by the model. Either decoded text or token ids, as a single sequence
        (`str` / `list[int]` / 1D array / 1D tensor) or a batch (`list[str]` / `list[list[int]]` /
        2D array / 2D tensor). Note that this should contain only model output, not any preceding
        prompt text (that goes in `prefix`).
    schema (`dict`, *optional*):
        A response template that indicates the expected output format and how parsing should be
        performed. If not provided, the tokenizer's `response_template` attribute will be used.
    prefix (`str`, token ids, 1D/2D tensor, or a list of these):
        The prompt that came before generation. This is necessary because many chat templates
        pre-write part of the message, so we need to see the prompt to parse correctly. For a batched
        `response`, pass either a singl
... (docstring cut; full text in the package source or upstream/)
```
- `pretrained_vocab_files_map` = dict

#### `TokenizersBackend.push_to_hub(self, repo_id: str, *, commit_message: str | None = None, commit_description: str | None = None, private: bool | None = None, token: bool | str | None = None, revision: str | None = None, create_pr: bool = False, max_shard_size: int | str | None = '50GB', tags: list[str] | None = None) -> str`

```text
Upload the tokenizer files to the 🤗 Model Hub.

Parameters:
    repo_id (`str`):
        The name of the repository you want to push your tokenizer to. It should contain your organization name
        when pushing to a given organization.
    commit_message (`str`, *optional*):
        Message to commit while pushing. Will default to `"Upload tokenizer"`.
    commit_description (`str`, *optional*):
        The description of the commit that will be created
    private (`bool`, *optional*):
        Whether to make the repo private. If `None` (default), the repo will be public unless the organization's default is private. This value is ignored if the repo already exists.
    token (`bool` or `str`, *optional*):
        The token to use as HTTP bearer authorization for remote files. If `True` (default), will use the token generated
        when running `hf auth login` (stored in `~/.huggingface`).
    revision (`str`, *optional*):
        Branch to push the uploaded files to.
    create_pr (`bool`, *optional*, defaults to `False`):
        Whether or not to create a PR with the uploaded files or directly commit.
    max_shard_size (`int` or `str`, *optional*, defaults to `"50GB"`):
        Only applicable for models. The maximum size for a checkpoint before being sharded. Checkpoints shard
        will then be each of size lower than this size. If expressed as a string, needs to be digits followed
        by a unit (like `"5MB"`).
    tags (`list[str]`, *optional*):
        List
... (docstring cut; full text in the package source or upstream/)
```

#### `TokenizersBackend.register_for_auto_class(auto_class='AutoTokenizer')`

```text
Register this class with a given auto class. This should only be used for custom tokenizers as the ones in the
library are already mapped with `AutoTokenizer`.

Args:
    auto_class (`str` or `type`, *optional*, defaults to `"AutoTokenizer"`):
        The auto class to register this new tokenizer with.
```

#### `TokenizersBackend.save_chat_templates(self, save_directory: 'str | os.PathLike', tokenizer_config: 'dict', filename_prefix: 'str | None', save_jinja_files: 'bool')`

```text
Writes chat templates out to the save directory if we're using the new format, and removes them from
the tokenizer config if present. If we're using the legacy format, it doesn't write any files, and instead
writes the templates to the tokenizer config in the correct format.
```

#### `TokenizersBackend.save_pretrained(self, save_directory: str | os.PathLike, legacy_format: bool | None = None, filename_prefix: str | None = None, push_to_hub: bool = False, save_format: str | None = None, **kwargs) -> tuple[str, ...]`

```text
Save the full tokenizer state.


Extends [`~tokenization_utils_base.PreTrainedTokenizerBase.save_pretrained`] with
`save_format` support, for tokenizers converted from a native vocabulary file
(e.g. Mistral's `tekken.json`). See the base method for `legacy_format`,
`filename_prefix`, and `push_to_hub`.

Args:
    save_format (`str`, *optional*):
        `"mistral"` to save as a native `tekken.json` by copying the original
        file (requires the original tekken vocabulary file to be available). The name is
        normalized to `tekken.json` on save, and the instantiated tokenizer must still match
        it exactly.
        `"hf"` or `None` for the default HuggingFace format.
    kwargs (`dict[str, Any]`, *optional*):
        Additional key word arguments passed along to the [`~utils.PushToHubMixin.push_to_hub`] method.

Returns:
    A tuple of `str`: The files saved.
```

#### `TokenizersBackend.save_vocabulary(self, save_directory: str, filename_prefix: str | None = None) -> tuple[str]`

```text
Save only the vocabulary of the tokenizer (vocabulary + added tokens).

This method won't save the configuration and special token mappings of the tokenizer. Use
[`~PreTrainedTokenizerFast._save_pretrained`] to save the whole state of the tokenizer.

Args:
    save_directory (`str`):
        The directory in which to save the vocabulary.
    filename_prefix (`str`, *optional*):
        An optional prefix to add to the named of the saved files.

Returns:
    `tuple(str)`: Paths to the files saved.
```

#### `TokenizersBackend.set_truncation_and_padding(self, padding_strategy: transformers.utils.generic.PaddingStrategy, truncation_strategy: transformers.tokenization_utils_base.TruncationStrategy, max_length: int, stride: int, pad_to_multiple_of: int | None, padding_side: str | None)`

```text
Define the truncation and the padding strategies for fast tokenizers (provided by HuggingFace tokenizers
library) and restore the tokenizer settings afterwards.

The provided tokenizer has no padding / truncation strategy before the managed section. If your tokenizer set a
padding / truncation strategy before, then it will be reset to no padding / truncation when exiting the managed
section.

Args:
    padding_strategy ([`~utils.PaddingStrategy`]):
        The kind of padding that will be applied to the input
    truncation_strategy ([`~tokenization_utils_base.TruncationStrategy`]):
        The kind of truncation that will be applied to the input
    max_length (`int`):
        The maximum size of a sequence.
    stride (`int`):
        The stride to use when handling overflow.
    pad_to_multiple_of (`int`, *optional*):
        If set will pad the sequence to a multiple of the provided value. This is especially useful to enable
        the use of Tensor Cores on NVIDIA hardware with compute capability `>= 7.5` (Volta).
    padding_side (`str`, *optional*):
        The side on which the model should have padding applied. Should be selected between ['right', 'left'].
        Default value is picked from the class attribute of the same name.
```
- `slow_tokenizer_class` = NoneType
- `special_tokens_map` property: `dict[str, str]`: A flat dictionary mapping named special token attributes to their string values.

#### `TokenizersBackend.tokenize(self, text: str, pair: str | None = None, add_special_tokens: bool = False, **kwargs) -> list[str]`

```text
Converts a string into a sequence of tokens, replacing unknown tokens with the `unk_token`.

Args:
    text (`str`):
        The sequence to be encoded.
    pair (`str`, *optional*):
        A second sequence to be encoded with the first.
    add_special_tokens (`bool`, *optional*, defaults to `False`):
        Whether or not to add the special tokens associated with the corresponding model.
    kwargs (additional keyword arguments, *optional*):
        Will be passed to the underlying model specific encode method. See details in
        [`~PreTrainedTokenizerBase.__call__`]

Returns:
    `list[str]`: The list of tokens.
```

#### `TokenizersBackend.train_new_from_iterator(self, text_iterator, vocab_size, length=None, new_special_tokens=None, special_tokens_map=None, **kwargs)`

```text
Trains a tokenizer on a new corpus with the same defaults (in terms of special tokens or tokenization pipeline)
as the current one.

Args:
    text_iterator (generator of `list[str]`):
        The training corpus. Should be a generator of batches of texts, for instance a list of lists of texts
        if you have everything in memory.
    vocab_size (`int`):
        The size of the vocabulary you want for your tokenizer.
    length (`int`, *optional*):
        The total number of sequences in the iterator. This is used to provide meaningful progress tracking
    new_special_tokens (list of `str` or `AddedToken`, *optional*):
        A list of new special tokens to add to the tokenizer you are training.
    special_tokens_map (`dict[str, str]`, *optional*):
        If you want to rename some of the special tokens this tokenizer uses, pass along a mapping old special
        token name to new special token name in this argument.
    kwargs (`dict[str, Any]`, *optional*):
        Additional keyword arguments passed along to the trainer from the 🤗 Tokenizers library.

Returns:
    [`PreTrainedTokenizerFast`]: A new tokenizer of the same type as the original one, trained on
    `text_iterator`.
```
- `truncation_side` = str

#### `TokenizersBackend.update_post_processor(self)`

```text
Updates the underlying post processor with the current `bos_token` and `eos_token`.
```
- `vocab` property (name used in intelkb)
- `vocab_files_names` = dict
- `vocab_size` property: `int`: Size of the base vocabulary (without the added tokens).

### `transformers.modeling_outputs.TokenClassifierOutput` (class)

Source: `transformers/modeling_outputs.py:1239`.

Signature: `TokenClassifierOutput(loss: torch.Tensor | None = None, logits: torch.Tensor | None = None, hidden_states: tuple[torch.Tensor, ...] | None = None, attentions: tuple[torch.Tensor, ...] | None = None) -> None`

```text
Base class for outputs of token classification models.

Args:
    loss (`torch.Tensor` of shape `(1,)`, *optional*, returned when `labels` is provided) :
        Classification loss.
    logits (`torch.Tensor` of shape `(batch_size, sequence_length, config.num_labels)`):
        Classification scores (before SoftMax).
    hidden_states (`tuple(torch.Tensor)`, *optional*, returned when `output_hidden_states=True` is passed or when `config.output_hidden_states=True`):
        Tuple of `torch.Tensor` (one for the output of the embeddings, if the model has an embedding layer, +
        one for the output of each layer) of shape `(batch_size, sequence_length, hidden_size)`.

        Hidden-states of the model at the output of each layer plus the optional initial embedding outputs.
    attentions (`tuple(torch.Tensor)`, *optional*, returned when `output_attentions=True` is passed or when `config.output_attentions=True`):
        Tuple of `torch.Tensor` (one for each layer) of shape `(batch_size, num_heads, sequence_length,
        sequence_length)`.

        Attentions weights after the attention softmax, used to compute the weighted average in the self-attention
        heads.
```

Public members:


#### `TokenClassifierOutput.__init__(self, loss: torch.Tensor | None = None, logits: torch.Tensor | None = None, hidden_states: tuple[torch.Tensor, ...] | None = None, attentions: tuple[torch.Tensor, ...] | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `attentions` = NoneType
- `cache_params` property: This property is used for BC of output.cache_params. Indeed, dynamo cannot trace the class if we override `__getattribute__` the same way as `__getitem__` to change the key, so it's the easiest way to

#### `TokenClassifierOutput.clear(...)` (name used in intelkb)

```text
od.clear() -> None.  Remove all items from od.
```

#### `TokenClassifierOutput.copy(...)`

```text
od.copy() -> a shallow copy of od
```

#### `TokenClassifierOutput.fromkeys(iterable, value=None)` (name used in intelkb)

```text
Create a new ordered dictionary with keys from iterable and values set to value.
```

#### `TokenClassifierOutput.get(self, key, default=None)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```
- `hidden_states` = NoneType

#### `TokenClassifierOutput.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `TokenClassifierOutput.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```
- `logits` = NoneType (name used in intelkb)
- `loss` = NoneType

#### `TokenClassifierOutput.move_to_end(self, /, key, last=True)`

```text
Move an existing element to the end (or beginning if last is false).

Raise KeyError if the element does not exist.
```
- `past_key_values` property: This property is used for BC of output.past_key_values. Indeed, dynamo cannot trace the class if we override `__getattribute__` the same way as `__getitem__` to change the key, so it's the easiest way

#### `TokenClassifierOutput.pop(self, *args, **kwargs)` (name used in intelkb)

```text
od.pop(key[,default]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `TokenClassifierOutput.popitem(self, /, last=True)`

```text
Remove and return a (key, value) pair from the dictionary.

Pairs are returned in LIFO order if last is true or FIFO order if false.
```

#### `TokenClassifierOutput.setdefault(self, *args, **kwargs)` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `TokenClassifierOutput.to_tuple(self) -> 'tuple'`

```text
Convert self to a tuple containing all the attributes/keys that are not `None`.
```

#### `TokenClassifierOutput.update(self, *args, **kwargs)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `TokenClassifierOutput.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```


## Modules intelkb imports from: public names

### `transformers`

- `ASTConfig` (class): This is the configuration class to store the configuration of a Audio Spectrogram TransformerModel. It is used to instantiate a Audio Spectrogram Transformer model according to the specified arguments
- `ASTFeatureExtractor` (class): Constructs a Audio Spectrogram Transformer (AST) feature extractor.
- `ASTForAudioClassification` (class): Audio Spectrogram Transformer model with an audio classification head on top (a linear layer on top of the pooled output) e.g. for datasets like AudioSet, Speech Commands v2.
- `ASTModel` (class): The bare Audio Spectrogram Transformer Model outputting raw hidden-states without any specific head on top.
- `ASTPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AXK1Config` (class): This is the configuration class to store the configuration of a AXK1Model. It is used to instantiate a Axk1 model according to the specified arguments, defining the model architecture. Instantiating a
- `AXK1ForCausalLM` (class): The Axk1 Model for causal language modeling.
- `AXK1ForSequenceClassification` (class): The None Model with a sequence classification/regression head on top e.g. for GLUE tasks.
- `AXK1ForTokenClassification` (class): The None transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `AXK1Model` (class): The bare Axk1 Model outputting raw hidden-states without any specific head on top.
- `AXK1PreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AXK2Config` (class): This is the configuration class to store the configuration of a AXK2Model. It is used to instantiate a Axk2 model according to the specified arguments, defining the model architecture. Instantiating a
- `AXK2ForCausalLM` (class): The Axk2 Model for causal language modeling.
- `AXK2ForSequenceClassification` (class): The None Model with a sequence classification/regression head on top e.g. for GLUE tasks.
- `AXK2ForTokenClassification` (class): The None transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `AXK2Model` (class): The bare Axk2 Model outputting raw hidden-states without any specific head on top.
- `AXK2PreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `Adafactor` (class): AdaFactor pytorch implementation can be used as a drop in replacement for Adam original fairseq code: https://github.com/pytorch/fairseq/blob/master/fairseq/optim/adafactor.py
- `AfmoeConfig` (class): AFMoE is an Adaptive Feedforward MoE (Mixture of Experts) model with token-choice routing, shared experts, and a hybrid attention mechanism combining sliding window and full attention patterns.
- `AfmoeForCausalLM` (class): The Afmoe Model for causal language modeling.
- `AfmoeModel` (class): The bare Afmoe Model outputting raw hidden-states without any specific head on top.
- `AfmoePreTrainedModel` (class): An abstract class to handle weights initialization and a simple interface for downloading and loading pretrained models.
- `Aimv2Config` (class): This is the configuration class to store the configuration of a Aimv2Model. It is used to instantiate a Aimv2 model according to the specified arguments, defining the model architecture. Instantiating
- `Aimv2Model` (class): The bare Aimv2 Model outputting raw hidden-states without any specific head on top.
- `Aimv2PreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `Aimv2TextConfig` (class): This is the configuration class to store the configuration of a Aimv2Model. It is used to instantiate a Aimv2 model according to the specified arguments, defining the model architecture. Instantiating
- `Aimv2TextModel` (class): The text model from AIMv2 without any head or projection on top.
- `Aimv2VisionConfig` (class): This is the configuration class to store the configuration of a Aimv2Model. It is used to instantiate a Aimv2 model according to the specified arguments, defining the model architecture. Instantiating
- `Aimv2VisionModel` (class): The Vision model from AIMv2 without any head or projection on top.
- `AlbertConfig` (class): This is the configuration class to store the configuration of a AlbertModel. It is used to instantiate a Albert model according to the specified arguments, defining the model architecture. Instantiati
- `AlbertForMaskedLM` (class): The Albert Model with a `language modeling` head on top."
- `AlbertForMultipleChoice` (class): The Albert Model with a multiple choice classification head on top (a linear layer on top of the pooled output and a softmax) e.g. for RocStories/SWAG tasks.
- `AlbertForPreTraining` (class): Albert Model with two heads on top as done during the pretraining: a `masked language modeling` head and a `sentence order prediction (classification)` head.
- `AlbertForQuestionAnswering` (class): The Albert transformer with a span classification head on top for extractive question-answering tasks like SQuAD (a linear layer on top of the hidden-states output to compute `span start logits` and `
- `AlbertForSequenceClassification` (class): Albert Model transformer with a sequence classification/regression head on top (a linear layer on top of the pooled output) e.g. for GLUE tasks.
- `AlbertForTokenClassification` (class): The Albert transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `AlbertModel` (class): The bare Albert Model outputting raw hidden-states without any specific head on top.
- `AlbertPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AlbertTokenizer` (class): Construct a "fast" ALBERT tokenizer (backed by HuggingFace's *tokenizers* library). Based on [Unigram](https://huggingface.co/docs/tokenizers/python/latest/components.html?highlight=unigram#models). T
- `AlignConfig` (class): This is the configuration class to store the configuration of a AlignModel. It is used to instantiate a Align model according to the specified arguments, defining the model architecture. Instantiating
- `AlignModel` (class): The bare Align Model outputting raw hidden-states without any specific head on top.
- `AlignPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AlignProcessor` (class): Constructs a AlignProcessor which wraps a image processor and a tokenizer into a single processor.
- `AlignTextConfig` (class): This is the configuration class to store the configuration of a AlignModel. It is used to instantiate a Align model according to the specified arguments, defining the model architecture. Instantiating
- `AlignTextModel` (class): The text model from ALIGN without any head or projection on top.
- `AlignVisionConfig` (class): This is the configuration class to store the configuration of a AlignModel. It is used to instantiate a Align model according to the specified arguments, defining the model architecture. Instantiating
- `AlignVisionModel` (class): The vision model from ALIGN without any head or projection on top.
- `AltCLIPConfig` (class): This is the configuration class to store the configuration of a AltCLIPModel. It is used to instantiate a Altclip model according to the specified arguments, defining the model architecture. Instantia
- `AltCLIPModel` (class): The bare Altclip Model outputting raw hidden-states without any specific head on top.
- `AltCLIPPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AltCLIPProcessor` (class): Constructs a AltCLIPProcessor which wraps a image processor and a tokenizer into a single processor.
- `AltCLIPTextConfig` (class): This is the configuration class to store the configuration of a AltCLIPModel. It is used to instantiate a Altclip model according to the specified arguments, defining the model architecture. Instantia
- `AltCLIPTextModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AltCLIPVisionConfig` (class): This is the configuration class to store the configuration of a AltCLIPModel. It is used to instantiate a Altclip model according to the specified arguments, defining the model architecture. Instantia
- `AltCLIPVisionModel` (class): The vision model from ALTCLIP without any head or projection on top.
- `AlternatingCodebooksLogitsProcessor` (class): [`LogitsProcessor`] enforcing alternated generation between the two codebooks of Bark.
- `AnyToAnyPipeline` (class): Multimodal Generation pipeline using an `AutoModelForMultimodalLM`. This pipeline generates text given any combination of multimodal data and text.When the underlying model is a conversational model, 
- `Apertus1p5Config` (class): This is the configuration class to store the configuration of a Apertus1p5Model. It is used to instantiate a Apertus1P5 model according to the specified arguments, defining the model architecture. Ins
- `Apertus1p5ForConditionalGeneration` (class): The Apertus1P5 Model for token generation conditioned on other modalities (e.g. image-text-to-text generation).
- `Apertus1p5ImageProcessor` (class): Constructs an Apertus 1.5 image processor with the training pipeline's resize policy. Args:     do_convert_rgb (`bool`, *kwargs*, *optional*, defaults to `True`):         Whether to convert the image 
- `Apertus1p5Model` (class): The bare Apertus1P5 Model outputting raw hidden-states without any specific head on top.
- `Apertus1p5PreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `Apertus1p5Processor` (class): Constructs an Apertus 1.5 processor for text, images, and audio. Parameters:     image_processor (`Apertus1p5ImageProcessor`):         The image processor is a required input.     feature_extractor (`
- `Apertus1p5TextConfig` (class): This is the configuration class to store the configuration of a Apertus1p5Model. It is used to instantiate a Apertus1P5 model according to the specified arguments, defining the model architecture. Ins
- `Apertus1p5TextForCausalLM` (class): The Apertus1P5 Model for causal language modeling.
- `Apertus1p5TextModel` (class): The bare Apertus1P5 Text Model outputting raw hidden-states without any specific head on top.
- `Apertus1p5TextPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `Apertus1p5VisionTokenizerConfig` (class): This is the configuration class to store the configuration of a Apertus1p5Model. It is used to instantiate a Apertus1P5 model according to the specified arguments, defining the model architecture. Ins
- `Apertus1p5VisionTokenizerModel` (class): Encode-only EMU3.5 vision tokenizer used by Apertus 1.5: a 2D VQGAN encoder as in Chameleon, followed by a quantizer that picks the codebook entry with the largest inner product. It returns hard codeb
- `Apertus1p5VisionTokenizerPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `ApertusConfig` (class): This is the configuration class to store the configuration of a ApertusModel. It is used to instantiate a Apertus model according to the specified arguments, defining the model architecture. Instantia
- `ApertusForCausalLM` (class): The Apertus Model for causal language modeling.
- `ApertusForTokenClassification` (class): The None transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `ApertusModel` (class): The bare Apertus Model outputting raw hidden-states without any specific head on top.
- `ApertusPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AqlmConfig` (class): This is a wrapper class about `aqlm` parameters.
- `ArceeConfig` (class): This is the configuration class to store the configuration of a ArceeModel. It is used to instantiate a Arcee model according to the specified arguments, defining the model architecture. Instantiating
- `ArceeForCausalLM` (class): The Arcee Model for causal language modeling.
- `ArceeForQuestionAnswering` (class): The Arcee transformer with a span classification head on top for extractive question-answering tasks like SQuAD (a linear layer on top of the hidden-states output to compute `span start logits` and `s
- `ArceeForSequenceClassification` (class): The Arcee Model with a sequence classification/regression head on top e.g. for GLUE tasks.
- `ArceeForTokenClassification` (class): The Arcee transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `ArceeModel` (class): The bare Arcee Model outputting raw hidden-states without any specific head on top.
- `ArceePreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AriaConfig` (class): This is the configuration class to store the configuration of a AriaModel. It is used to instantiate a Aria model according to the specified arguments, defining the model architecture. Instantiating a
- `AriaForConditionalGeneration` (class): Aria model for conditional generation tasks.
- `AriaImageProcessor` (class): Constructs a AriaImageProcessor image processor. Args:     do_convert_rgb (`bool`, *kwargs*, *optional*, defaults to `True`):         Whether to convert the image to RGB.     do_resize (`bool`, *kwarg
- `AriaImageProcessorPil` (class): Constructs a AriaImageProcessor image processor. Args:     do_convert_rgb (`bool`, *kwargs*, *optional*, defaults to `True`):         Whether to convert the image to RGB.     do_resize (`bool`, *kwarg
- `AriaModel` (class): The Aria model which consists of a vision backbone and a language model, without a language modeling head.
- `AriaPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AriaProcessor` (class): Constructs a AriaProcessor which wraps a image processor and a tokenizer into a single processor.
- `AriaTextConfig` (class): This is the configuration class to store the configuration of a AriaModel. It is used to instantiate a Aria model according to the specified arguments, defining the model architecture. Instantiating a
- `AriaTextForCausalLM` (class): The Aria Model for causal language modeling.
- `AriaTextModel` (class): The bare Aria Text Model outputting raw hidden-states without any specific head on top.
- `AriaTextPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AsyncTextIteratorStreamer` (class): Streamer that stores print-ready text in a queue, to be used by a downstream application as an async iterator. This is useful for applications that benefit from accessing the generated text asynchrono
- `AttentionInterface` (class): Dict-like object keeping track of allowed attention functions. You can easily add a new attention function with a call to `register()`. If a model needs to locally overwrite an existing attention func
- `AttentionMaskInterface` (class): Dict-like object keeping track of a class-wide mapping, as well as a local one. Allows to have library-wide modifications through the class mapping, as well as local modifications in a single file wit
- `AudioClassificationPipeline` (class): Audio classification pipeline using any `AutoModelForAudioClassification`. This pipeline predicts the class of a raw waveform or an audio file. In case of an audio file, ffmpeg should be installed to 
- `AudioFlamingo3Config` (class): This is the configuration class to store the configuration of a AudioFlamingo3Model. It is used to instantiate a Audioflamingo3 model according to the specified arguments, defining the model architect
- `AudioFlamingo3Encoder` (class): The audio model from AudioFlamingo3 without any head or projection on top.
- `AudioFlamingo3EncoderConfig` (class): This is the configuration class to store the configuration of a AudioFlamingo3Model. It is used to instantiate a Audioflamingo3 model according to the specified arguments, defining the model architect
- `AudioFlamingo3ForConditionalGeneration` (class): The AudioFlamingo3 model which consists of a fine-tuned Whisper encoder, a multi-modal projector and a Qwen2 language model.
- `AudioFlamingo3Model` (class): The AudioFlamingo3 model (fine-tuned Whisper encoder, multi-modal projector, Qwen2 language model), without a language modeling head.
- `AudioFlamingo3PreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AudioFlamingo3Processor` (class): Constructs a AudioFlamingo3Processor which wraps a feature extractor and a tokenizer into a single processor.
- `AudioKwargs` (class): Keyword arguments for audio processing.
- `AutoBackbone` (class)
- `AutoConfig` (class): This is a generic configuration class that will be instantiated as one of the configuration classes of the library when created with the [`~AutoConfig.from_pretrained`] class method.
- `AutoFeatureExtractor` (class): This is a generic feature extractor class that will be instantiated as one of the feature extractor classes of the library when created with the [`AutoFeatureExtractor.from_pretrained`] class method.
- `AutoImageProcessor` (class): This is a generic image processor class that will be instantiated as one of the image processor classes of the library when created with the [`AutoImageProcessor.from_pretrained`] class method.
- `AutoModel` (class): This is a generic model class that will be instantiated as one of the base model classes of the library when created with the [`~AutoModel.from_pretrained`] class method or the [`~AutoModel.from_confi
- `AutoModelForAudioClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a audio classification head) when created with the [`~AutoModelForAudioClassification.from_pret
- `AutoModelForAudioFrameClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a audio frame (token) classification head) when created with the [`~AutoModelForAudioFrameClass
- `AutoModelForAudioTokenization` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a audio tokenization through codebooks head) when created with the [`~AutoModelForAudioTokeniza
- `AutoModelForAudioXVector` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a audio retrieval via x-vector head) when created with the [`~AutoModelForAudioXVector.from_pre
- `AutoModelForCTC` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a connectionist temporal classification head) when created with the [`~AutoModelForCTC.from_pre
- `AutoModelForCausalLM` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a causal language modeling head) when created with the [`~AutoModelForCausalLM.from_pretrained`
- `AutoModelForDecision` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a decision head) when created with the [`~AutoModelForDecision.from_pretrained`] class method o
- `AutoModelForDepthEstimation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a depth estimation head) when created with the [`~AutoModelForDepthEstimation.from_pretrained`]
- `AutoModelForDocumentQuestionAnswering` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a document question answering head) when created with the [`~AutoModelForDocumentQuestionAnswer
- `AutoModelForImageClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a image classification head) when created with the [`~AutoModelForImageClassification.from_pret
- `AutoModelForImageMatting` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a image matting head) when created with the [`~AutoModelForImageMatting.from_pretrained`] class
- `AutoModelForImageSegmentation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a image segmentation head) when created with the [`~AutoModelForImageSegmentation.from_pretrain
- `AutoModelForImageTextToText` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a image-text-to-text modeling head) when created with the [`~AutoModelForImageTextToText.from_p
- `AutoModelForImageToImage` (class)
- `AutoModelForInstanceSegmentation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a instance segmentation head) when created with the [`~AutoModelForInstanceSegmentation.from_pr
- `AutoModelForKeypointDetection` (class)
- `AutoModelForKeypointMatching` (class)
- `AutoModelForMaskGeneration` (class)
- `AutoModelForMaskedImageModeling` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a masked image modeling head) when created with the [`~AutoModelForMaskedImageModeling.from_pre
- `AutoModelForMaskedLM` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a masked language modeling head) when created with the [`~AutoModelForMaskedLM.from_pretrained`
- `AutoModelForMultimodalLM` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a multimodal generation head) when created with the [`~AutoModelForMultimodalLM.from_pretrained
- `AutoModelForMultipleChoice` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a multiple choice head) when created with the [`~AutoModelForMultipleChoice.from_pretrained`] c
- `AutoModelForNextSentencePrediction` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a next sentence prediction head) when created with the [`~AutoModelForNextSentencePrediction.fr
- `AutoModelForNormalEstimation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a normal estimation head) when created with the [`~AutoModelForNormalEstimation.from_pretrained
- `AutoModelForObjectDetection` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a object detection head) when created with the [`~AutoModelForObjectDetection.from_pretrained`]
- `AutoModelForPointmapEstimation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a pointmap estimation head) when created with the [`~AutoModelForPointmapEstimation.from_pretra
- `AutoModelForPoseEstimation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a pose estimation head) when created with the [`~AutoModelForPoseEstimation.from_pretrained`] c
- `AutoModelForPreTraining` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a pretraining head) when created with the [`~AutoModelForPreTraining.from_pretrained`] class me
- `AutoModelForQuestionAnswering` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a question answering head) when created with the [`~AutoModelForQuestionAnswering.from_pretrain
- `AutoModelForRNNT` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a RNN transducer head) when created with the [`~AutoModelForRNNT.from_pretrained`] class method
- `AutoModelForSemanticSegmentation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a semantic segmentation head) when created with the [`~AutoModelForSemanticSegmentation.from_pr
- `AutoModelForSeq2SeqLM` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a sequence-to-sequence language modeling head) when created with the [`~AutoModelForSeq2SeqLM.f
- `AutoModelForSequenceClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a sequence classification head) when created with the [`~AutoModelForSequenceClassification.fro
- `AutoModelForSpeechSeq2Seq` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a sequence-to-sequence speech-to-text modeling head) when created with the [`~AutoModelForSpeec
- `AutoModelForTDT` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a token-and-duration transducer head) when created with the [`~AutoModelForTDT.from_pretrained`
- `AutoModelForTableQuestionAnswering` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a table question answering head) when created with the [`~AutoModelForTableQuestionAnswering.fr
- `AutoModelForTableRecognition` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a table recognition head) when created with the [`~AutoModelForTableRecognition.from_pretrained
- `AutoModelForTextEncoding` (class)
- `AutoModelForTextRecognition` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a text recognition head) when created with the [`~AutoModelForTextRecognition.from_pretrained`]
- `AutoModelForTextToSpectrogram` (class)
- `AutoModelForTextToWaveform` (class)
- `AutoModelForTimeSeriesPrediction` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a time-series prediction head) when created with the [`~AutoModelForTimeSeriesPrediction.from_p
- `AutoModelForTokenClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a token classification head) when created with the [`~AutoModelForTokenClassification.from_pret
- `AutoModelForUniversalSegmentation` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a universal image segmentation head) when created with the [`~AutoModelForUniversalSegmentation
- `AutoModelForVideoClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a video classification head) when created with the [`~AutoModelForVideoClassification.from_pret
- `AutoModelForVisualQuestionAnswering` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a visual question answering head) when created with the [`~AutoModelForVisualQuestionAnswering.
- `AutoModelForZeroShotImageClassification` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a zero-shot image classification head) when created with the [`~AutoModelForZeroShotImageClassi
- `AutoModelForZeroShotObjectDetection` (class): This is a generic model class that will be instantiated as one of the model classes of the library (with a zero-shot object detection head) when created with the [`~AutoModelForZeroShotObjectDetection
- `AutoProcessor` (class): This is a generic processor class that will be instantiated as one of the processor classes of the library when created with the [`AutoProcessor.from_pretrained`] class method.
- `AutoRoundConfig` (class): This is a wrapper class about all possible attributes and features that you can play with a model that has been loaded AutoRound quantization.
- `AutoTokenizer` (class): This is a generic tokenizer class that will be instantiated as one of the tokenizer classes of the library when created with the [`AutoTokenizer.from_pretrained`] class method.
- `AutoVideoProcessor` (class): This is a generic video processor class that will be instantiated as one of the video processor classes of the library when created with the [`AutoVideoProcessor.from_pretrained`] class method.
- `AutoformerConfig` (class): This is the configuration class to store the configuration of a AutoformerModel. It is used to instantiate a Autoformer model according to the specified arguments, defining the model architecture. Ins
- `AutoformerForPrediction` (class): The Autoformer Model with a distribution head on top for time-series forecasting.
- `AutoformerModel` (class): The bare Autoformer Model outputting raw hidden-states without any specific head on top.
- `AutoformerPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AutomaticSpeechRecognitionPipeline` (class): Pipeline that aims at extracting spoken text contained within some audio.
- `AwqConfig` (class): This is a wrapper class about all possible attributes and features that you can play with a model that has been loaded using `auto-awq` library awq quantization relying on auto_awq backend.
- `AyaVisionConfig` (class): This is the configuration class to store the configuration of a AyaVisionModel. It is used to instantiate a Aya Vision model according to the specified arguments, defining the model architecture. Inst
- `AyaVisionForConditionalGeneration` (class): The AYA_VISION model which consists of a vision backbone and a language model.
- `AyaVisionModel` (class): The AyaVision model which consists of a vision backbone and a language model, without a language modeling head.
- `AyaVisionPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `AyaVisionProcessor` (class): Constructs a AyaVisionProcessor which wraps a image processor and a tokenizer into a single processor.
- `BackboneConfigMixin` (class): A Mixin to support handling the `out_features` and `out_indices` attributes for the backbone configurations.
- `BackboneMixin` (class)
- `BailingHybridConfig` (class): This is the configuration class to store the configuration of a BailingHybridModel. It is used to instantiate a Bailing Hybrid model according to the specified arguments, defining the model architectu
- `BailingHybridForCausalLM` (class): The Bailing Hybrid Model for causal language modeling.
- `BailingHybridModel` (class): The bare Bailing Hybrid Model outputting raw hidden-states without any specific head on top.
- `BailingHybridPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BambaConfig` (class): The BambaModel is a hybrid [mamba2](https://github.com/state-spaces/mamba) architecture with SwiGLU. The checkpoints are  jointly trained by IBM, Princeton, and UIUC.
- `BambaForCausalLM` (class): The Bamba Model for causal language modeling.
- `BambaModel` (class): The bare Bamba Model outputting raw hidden-states without any specific head on top.
- `BambaPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BarkCausalModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BarkCoarseConfig` (class): This is the configuration class to store the configuration of a BarkModel. It is used to instantiate a Bark model according to the specified arguments, defining the model architecture. Instantiating a
- `BarkCoarseModel` (class): Bark coarse acoustics model. It shares the same architecture as the semantic (or text) model. It is a GPT-2 like autoregressive model with a language modeling head on top.
- `BarkConfig` (class): This is the configuration class to store the configuration of a BarkModel. It is used to instantiate a Bark model according to the specified arguments, defining the model architecture. Instantiating a
- `BarkFineConfig` (class): This is the configuration class to store the configuration of a BarkModel. It is used to instantiate a Bark model according to the specified arguments, defining the model architecture. Instantiating a
- `BarkFineModel` (class): Bark fine acoustics model. It is a non-causal GPT-like model with `config.n_codes_total` embedding layers and language modeling heads, one for each codebook.
- `BarkModel` (class): The full Bark model, a text-to-speech model composed of 4 sub-models: - [`BarkSemanticModel`] (also referred to as the 'text' model): a causal auto-regressive transformer model that takes as input tok
- `BarkPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BarkProcessor` (class): Constructs a BarkProcessor which wraps a tokenizer into a single processor.
- `BarkSemanticConfig` (class): This is the configuration class to store the configuration of a BarkModel. It is used to instantiate a Bark model according to the specified arguments, defining the model architecture. Instantiating a
- `BarkSemanticModel` (class): Bark semantic (or text) model. It shares the same architecture as the coarse model. It is a GPT-2 like autoregressive model with a language modeling head on top.
- `BartConfig` (class): This is the configuration class to store the configuration of a BartModel. It is used to instantiate a Bart model according to the specified arguments, defining the model architecture. Instantiating a
- `BartForCausalLM` (class): BART decoder with a language modeling head on top (linear layer with weights tied to the input embeddings).
- `BartForConditionalGeneration` (class): The BART Model with a language modeling head. Can be used for summarization.
- `BartForQuestionAnswering` (class): The Bart transformer with a span classification head on top for extractive question-answering tasks like SQuAD (a linear layer on top of the hidden-states output to compute `span start logits` and `sp
- `BartForSequenceClassification` (class): Bart model with a sequence classification/head on top (a linear layer on top of the pooled output) e.g. for GLUE tasks.
- `BartModel` (class): The bare Bart Model outputting raw hidden-states without any specific head on top.
- `BartPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BartPretrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BartTokenizer` (class): Construct a RoBERTa tokenizer (backed by HuggingFace's tokenizers library). Based on Byte-Pair-Encoding.
- `BartTokenizerFast` (class): Construct a RoBERTa tokenizer (backed by HuggingFace's tokenizers library). Based on Byte-Pair-Encoding.
- `BarthezTokenizer` (class): Adapted from [`CamembertTokenizer`] and [`BartTokenizer`]. Construct a "fast" BARThez tokenizer. Based on [SentencePiece](https://github.com/google/sentencepiece).
- `BartphoTokenizer` (class)
- `BaseImageProcessor` (class): Base class for image processors with an inheritance-based backend architecture.
- `BaseVideoProcessor` (class): Torchvision backend for GPU-accelerated batched image processing.
- `BasicTokenizer` (class): Constructs a BasicTokenizer that will run basic tokenization (punctuation splitting, lower casing, etc.).
- `BatchEncoding` (class): Holds the output of the [`~tokenization_utils_base.PreTrainedTokenizerBase.__call__`], [`~tokenization_utils_base.PreTrainedTokenizerBase.encode_plus`] and [`~tokenization_utils_base.PreTrainedTokeniz
- `BatchFeature` (class): Holds the output of the [`~SequenceFeatureExtractor.pad`] and feature extractor specific `__call__` methods.
- `BayesianDetectorConfig` (class): This is the configuration class to store the configuration of a [`BayesianDetectorModel`]. It is used to instantiate a Bayesian Detector model according to the specified arguments.
- `BayesianDetectorModel` (class): Bayesian classifier for watermark detection.
- `BeamConfig` (class): This is the configuration class to store the configuration of a BeamModel. It is used to instantiate a Beam model according to the specified arguments, defining the model architecture. Instantiating a
- `BeamForCausalLM` (class): The Beam Model for causal language modeling.
- `BeamForTokenClassification` (class): The None transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `BeamModel` (class): The bare Beam Model outputting raw hidden-states without any specific head on top.
- `BeamPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BeitBackbone` (class): BEiT backbone, to be used with frameworks like DETR and MaskFormer.
- `BeitConfig` (class): This is the configuration class to store the configuration of a BeitModel. It is used to instantiate a Beit model according to the specified arguments, defining the model architecture. Instantiating a
- `BeitForImageClassification` (class): Beit Model transformer with an image classification head on top (a linear layer on top of the average of the final hidden states of the patch tokens) e.g. for ImageNet.
- `BeitForMaskedImageModeling` (class): Beit Model transformer with a 'language' modeling head on top. BEiT does masked image modeling by predicting visual tokens of a Vector-Quantize Variational Autoencoder (VQ-VAE), whereas other vision m
- `BeitForSemanticSegmentation` (class): The Beit Model with a semantic segmentation head on top e.g. for ADE20K, CityScapes.
- `BeitImageProcessor` (class): Constructs a BeitImageProcessor image processor. Args:     do_convert_rgb (`bool`, *kwargs*, *optional*):         Whether to convert the image to RGB.     do_resize (`bool`, *kwargs*, *optional*, defa
- `BeitImageProcessorPil` (class): Constructs a BeitImageProcessor image processor. Args:     do_convert_rgb (`bool`, *kwargs*, *optional*):         Whether to convert the image to RGB.     do_resize (`bool`, *kwargs*, *optional*, defa
- `BeitModel` (class): The bare Beit Model outputting raw hidden-states without any specific head on top.
- `BeitPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BertConfig` (class): This is the configuration class to store the configuration of a BertModel. It is used to instantiate a Bert model according to the specified arguments, defining the model architecture. Instantiating a
- `BertForMaskedLM` (class): The Bert Model with a `language modeling` head on top."
- `BertForMultipleChoice` (class): The Bert Model with a multiple choice classification head on top (a linear layer on top of the pooled output and a softmax) e.g. for RocStories/SWAG tasks.
- `BertForNextSentencePrediction` (class): Bert Model with a `next sentence prediction (classification)` head on top.
- `BertForPreTraining` (class): Bert Model with two heads on top as done during the pretraining: a `masked language modeling` head and a `next sentence prediction (classification)` head.
- `BertForQuestionAnswering` (class): The Bert transformer with a span classification head on top for extractive question-answering tasks like SQuAD (a linear layer on top of the hidden-states output to compute `span start logits` and `sp
- `BertForSequenceClassification` (class): Bert Model transformer with a sequence classification/regression head on top (a linear layer on top of the pooled output) e.g. for GLUE tasks.
- `BertForTokenClassification` (class): The Bert transformer with a token classification head on top (a linear layer on top of the hidden-states output) e.g. for Named-Entity-Recognition (NER) tasks.
- `BertGenerationConfig` (class): This is the configuration class to store the configuration of a Bert GenerationModel. It is used to instantiate a Bert Generation model according to the specified arguments, defining the model archite
- `BertGenerationDecoder` (class): BertGeneration Model with a `language modeling` head on top for CLM fine-tuning.
- `BertGenerationEncoder` (class): The bare BertGeneration model transformer outputting raw hidden-states without any specific head on top.
- `BertGenerationPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BertGenerationTokenizer` (class)
- `BertJapaneseTokenizer` (class): Construct a BERT tokenizer for Japanese text.
- `BertLMHeadModel` (class): Bert Model with a `language modeling` head on top for CLM fine-tuning.
- `BertLayer` (class): Base class for layers with gradient checkpointing.
- `BertModel` (class): The model can behave as an encoder (with only self-attention) as well as a decoder, in which case a layer of cross-attention is added between the self-attention layers, following the architecture desc
- `BertPreTrainedModel` (class): This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the library implements for all its model (such as downloading or saving, resizing the input emb
- `BertTokenizer` (class): Construct a BERT tokenizer (backed by HuggingFace's tokenizers library). Based on WordPiece.
- `BertTokenizerLegacy` (class): Construct a BERT tokenizer. Based on WordPiece.
- `BertweetTokenizer` (class): Constructs a BERTweet tokenizer, using Byte-Pair-Encoding.
- `BigBirdConfig` (class): This is the configuration class to store the configuration of a BigBirdModel. It is used to instantiate a Big Bird model according to the specified arguments, defining the model architecture. Instanti
- ... (list cut)
