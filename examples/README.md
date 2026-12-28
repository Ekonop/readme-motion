# Examples

Raw specs used by the project README figures.

```bash
readme-motion render examples/pipeline.motion --out docs/assets --img-width 900
readme-motion render examples/arch.motion --out docs/assets --img-width 900
readme-motion render examples/size.motion --out docs/assets --img-width 820
python3 -m json.tool examples/minimal.json >/dev/null
readme-motion render examples/minimal.json --out /tmp/rm-json
```

`minimal.json` is the same schema the DSL compiles to, if you prefer generating specs.
