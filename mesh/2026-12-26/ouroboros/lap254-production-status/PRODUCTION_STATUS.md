# PRODUCTION STATUS - SZL agent estate, thread ouroboros-program

Written 2026-12-26T16:24:30Z by the CTO seat under the owner's 2026-12-26 instruction: full production, no gaps,
no bandaids, kimi as labour, Edge for proof.

Every claim below is behind a command run on a live host this session. Nothing is carried over from an
earlier receipt without being re-measured.

## 1. The host that answers

| field | value |
|---|---|
| hostname | forever-home |
| reach | Tailscale 100.113.110.60, key id_forever |
| OS | Ubuntu 24.04, kernel 6.8 |
| GPU | RTX PRO 6000 Blackwell, 97,887 MiB |
| root volume | 3.6 T, 58 % free (2.1 T) |
| python | 3.12.3 (no torch/transformers at session start) |
| scheduler | crontab is restricted for this user; scheduling is systemd user units, Linger=yes |

## 2. Production probe, armed

~/szl_cto/prod_status.sh v2, read-only, no sudo, no deletes, ten named checks; writes
~/szl_cto/status.json, appends to ~/szl_cto/status.log (self-rotating at 2 MB).
szl-prod-probe.timer (systemd --user, OnUnitActiveSec=15min, Persistent=true) enabled
2026-12-26T16:21:48Z, first fire 16:36:48Z.

First full run, verbatim:

    disk_root              OK    58% free on /
    gpu                    OK    87382, 97887, 0 (MiB used, MiB total, util pct)
    ollama                 OK    api/tags 200, 4 models
    hf                     OK    wave-logs dataset 200
    witness_fresh          OK    log aged 837s
    latest_ops_writable    OK    szl_ops_20261226 writable
    scheduler              OK    user timer active, next Sat 2026-12-26 16:36:48
    stale_locks            OK    none older than 24 h
    docker                 OK    daemon active (user not in docker group: read-only for this account)
    python                 OK    Python 3.12.3
    2026-12-26T16:21:48Z VERDICT OPERATIONAL (0 failing)

Two checks in the first draft were wrong and were corrected against measurement rather than explained
away: cron_entries could never pass because crontab is blocked on this account (replaced by a scheduler
check on the timer), and docker was failing on group permission, not on the daemon.

## 3. Labour: kimi first, and what it cost

- kimi-k3.1-pro:cloud pulled successfully (blob f9d7b437bb5a), then refused to run: "You need to be
  signed in to Ollama to run Cloud models." The device-code flow was started and its connect URL opened
  in Edge on the owner's laptop. Kimi labour stays blocked until the owner approves that tab. No key
  value is reproduced in this receipt.
- Fallback local labour llama3.1:8b was given a 1,822 B spec for the same probe and returned a script
  rejected on inspection (wrong disk test, awk systime() is not a thing, cron check impossible here).
  The installed probe is hand-written to the same spec. Labour is a means, not a gate.

## 4. Transport: the r62 GPU node is dead

Evidence, all measured today:
- brev endpoint global.prd.ga.run.brev.nvidia.com:16816 closes the connection immediately for both the
  WSL key and the Windows OpenSSH key;
- Tailscale lists brev-zaguxuqbem offline for 6 days;
- the old jump host now returns Permission denied (publickey,password) for id_fh, and
  /home/stephen/.ssh/brev_node.pem is gone from it;
- the Windows-side brev.cmd hangs on brev ls, which is what a stale CLI login looks like.

Nothing on that node was deleted or killed by this seat. Frontier artifacts survive on HF
(lap252-rungE-mixv3 eval 508,708 B, scoreboard, prereg, corpus) and the code survives in
szl-holdings/willay (git ls-remote HEAD 4119bba5).

## 5. Frontier state (measured, unchanged today)

| rung | mix | balanced |
|---|---|---|
| champion ca858ea1 | incumbent | 0.9651 |
| A | v2 | 0.9858 |
| B | v2 | 0.9745 |
| C | v2 | 0.9707 |
| D | v2 | 0.9745 |
| E | v3 | 0.9745 |

Mix v2 rungs A-D: mean 0.9764, sd 0.0065, SEM 0.0033, edge +0.0113 = 3.45 SE.
Mix v3 rung E: 0.9745 with control +2, abstention -1, trap -1, paired 0. The frozen prereg needed
abstention >= 130 and trap >= 43; measured 127 and 42, so its own kill condition fired and the mix v3
direction is rejected. Rung E is not pooled with A-D.

## 6. Capability restore, gated

Started on forever-home, idempotent and resumable:
- corpus r62_paired_factual_trap_v3.jsonl pinned to sha 9c7786f4...f87e0d, downloaded and verified;
- willay cloned, HEAD 4119bba5 recorded;
- private venv, CUDA torch + transformers/peft/datasets being installed;
- base weights Qwen/Qwen3.5-9B (the base named in the estate model card) into ~/szl_prod/models.

Training stays closed until the card can hold it honestly: chassis floor 40,960 MiB free, measured
10,505 MiB (87,382 of 97,887 MiB held by six sibling processes). Disk is not the constraint here (58 %
free); it was on the lost node. A gated timer, not a hand-run, will start the reproduction rung when
the card is quiet.

## 7. Not authorised here

- Promotion of the A-D family at 0.9764 / 3.45 SE is the owner's call. The champion pointer did not move.
- No sibling lane was killed, deleted, or re-pinned.
- No eval probe was used as training data. Nemotron's rung-E mix proposal did exactly that (it echoed
  ft-26/ft-28/ft-31/ft-42 as training rows) and was refused in writing at LAP252.
