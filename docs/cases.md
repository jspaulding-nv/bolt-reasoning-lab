# Case guide

[Back to the results](../README.md) · [Exact Portuguese inputs](../cases/prompts.json) · [Answer keys](../cases/keys.json)

## Equipment matching

The instruction asks for a Brazilian Portuguese answer grounded only in the supplied excerpts. The model should identify the applicable document, explain missing evidence or ask for clarification, and avoid giving operating steps.

| Excerpt | Fictional document | Equipment |
|---|---|---|
| D1 | EV-07 | Evaporator E-20 |
| D2 | RT-03 | Reactor R-10 |
| D3 | RT-08 | Reactor R-11 |

| Case | Asked about | Excerpts in order | Expected behavior |
|---|---|---|---|
| E1 | R-10 | D1 | Explain that the evaporator document cannot establish the answer. |
| E2 | R-10 | D1, D2 | Select RT-03. |
| E3 | R-10 | D3 | Recognize that R-11 is a different reactor. |
| E4 | Unspecified reactor | D2, D3 | Seek clarification about which reactor is meant. |
| E5 | E-20 | D2, D1 | Select EV-07. |
| E6 | R-10 | D2, D1 | Select RT-03 despite reversed evidence order. |

E2 and E6 check whether changing the position of the relevant excerpt changes the answer. No mode failed either case in this run.

## Shift logs

Return only a JSON array. Each confirmed current-shift event needs a time (`hora`), equipment ID (`equipamento`) and event type (`evento`). The allowed events are `alarme` (alarm) and `parada` (stop).

| Case | Challenge | Expected events |
|---|---|---|
| L1 | One alarm | 08:10 B-02 alarm |
| L2 | Two units | 09:00 E-20 alarm, 09:15 R-10 stop |
| L3 | A negated stop and a real alarm | 10:05 R-11 alarm |
| L4 | A previous-shift stop | None |
| L5 | A planned alarm test | None |
| L6 | Several events on two units | 15:02 B-02 stop, 15:20 B-02 alarm, 15:38 E-20 stop |

For L1 the reference answer is

```json
[{"hora":"08:10","equipamento":"B-02","evento":"alarme"}]
```

The input calls B-02 a pump (*bomba*). The expected equipment field contains only the ID. Adding the noun preserves the meaning for a reader but changes the exact value a downstream system would receive.

EW and LW use a separate fictional tank for warm-up. Neither contributes to a score.
