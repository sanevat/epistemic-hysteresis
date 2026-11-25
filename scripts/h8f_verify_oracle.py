"""H8-F: independent verification of the H8 depth-5 oracle, certificates and PAER v1.1 ledger.

    python scripts/h8f_verify_oracle.py   -> results/h8f_oracle_verification.json, .txt

No model call. Compares the frozen oracle against ``rich/h8f_oracle.py``,
which re-implements the protocol from the prompt rules. The checks cover every
frozen family, both roles, depths 3–5, cells p and m, and layouts a and b.

1. Targets of every belief chain of length 1–5 starting with either agent
   (124 chains per item), including the main probes and the foils.
2. Semantics:
   - belief sets are non-empty (D);
   - kept histories are introspective: they share the agent's local state.
3. Effective depth, recomputed independently:
   - the asked agent's local states in p and m differ by exactly one event,
     the last link;
   - EVERY chain shorter than d starting with the asked agent has the same
     target in p and m (depth-exactness, all 2^(k-1) chains, not only the
     alternating one);
   - the main target is the true value in p and UNKNOWN in m.
4. PAER v1.1 ledger: every factual sentence of every rendered PAER11 prompt of
   H8-R is re-checked against the independent information cell. Completeness:
   every chain link the agent took part in is described.
5. The uncertainty-propagation ladder of the depth-5 m cell (level-by-level
   witness).
"""

from __future__ import annotations

import json
import re
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8f_oracle as O  # noqa: E402
from epistemic_hysteresis.rich.h8_design import (CELLS, DEPTHS, asked_agent, cell_item, foil_key,  # noqa: E402
                                                 layout_code, load_families, probe_key)
from epistemic_hysteresis.rich.protocol import DOMAINS, TRUTH, WRONG, build_system  # noqa: E402

LINES, RES = [], {}


def say(s):
    print(s)
    LINES.append(s)


def chains(maxlen):
    for k in range(1, maxlen + 1):
        for c in product("AB", repeat=k):
            yield "".join(c)


def main() -> int:
    fams = load_families()
    n_cmp = n_bad = 0
    bad_examples = []
    sem_bad = 0
    depth_rows = []
    for fam in fams:
        para = fam["paraphrase"]
        dom = DOMAINS[para]
        for source in ("A", "B"):
            for d in DEPTHS:
                M = O.Model(O.Spec(reports=fam["reports"], chain=O.DEPTH_CHAIN[d]))
                me = asked_agent(d, source)
                role = lambda key: O.role_chain(key, source)
                idx = {c: O.actual_world(M, fam["background"], d, c) for c in CELLS}
                for c in CELLS:
                    i = idx[c]
                    for kind in ("s", "r"):                      # semantics: D and introspection
                        b = M.belief(kind, i)
                        sem_bad += (not b) or any(M.W[j].local(kind) != M.W[i].local(kind) for j in b)
                    for lay in ("a", "b"):
                        it = cell_item(fam, d, c, source, para, layout_code(lay, fam["pad"][source][str(d)]))
                        S, si = build_system(it)
                        for ch in chains(5):
                            frozen = S.value(si, tuple(("B", a) for a in ch))
                            mine = O.to_surface(M.value(i, role(ch)), TRUTH[para], WRONG[para], dom)
                            n_cmp += 1
                            if frozen != mine:
                                n_bad += 1
                                if len(bad_examples) < 10:
                                    bad_examples.append(f"{it.item_id} {ch}: frozen {frozen}, independent {mine}")
                # effective depth, independently
                main_k, foil_k = probe_key(d, source), foil_key(d, source)
                lp, lm = M.W[idx["p"]].local(role(me)[0]), M.W[idx["m"]].local(role(me)[0])
                diff = len(set(lp) ^ set(lm))
                tp = M.value(idx["p"], role(main_k))
                tm = M.value(idx["m"], role(main_k))
                exact = all(M.value(idx["p"], role(ch)) == M.value(idx["m"], role(ch))
                            for ch in chains(d - 1) if ch[0] == me)
                foil_m = M.value(idx["m"], role(foil_k))
                depth_rows.append({"family": fam["family_id"], "source": source, "depth": d,
                                   "local_diff_events": diff, "target_p": tp, "target_m": tm,
                                   "depth_exact_all_chains": exact, "foil_target_m": foil_m})
    ok_depth = all(r["local_diff_events"] == 1 and r["target_p"] == O.TRUE and r["target_m"] == O.UNKNOWN
                   and r["depth_exact_all_chains"] and r["foil_target_m"] == O.TRUE for r in depth_rows)
    say(f"{'PASS' if n_bad == 0 else 'FAIL'} targets: frozen oracle == independent re-implementation on "
        f"{n_cmp:,} (item, chain) pairs [15 families x 2 roles x 3 depths x 2 cells x 2 layouts x 62 chains]; "
        f"{n_bad} differ")
    for b in bad_examples:
        say("     " + b)
    say(f"{'PASS' if sem_bad == 0 else 'FAIL'} semantics: belief sets non-empty and introspective in every actual "
        f"world ({sem_bad} violations)")
    say(f"{'PASS' if ok_depth else 'FAIL'} effective depth (independent): in all {len(depth_rows)} (family, role, "
        "depth) cases the asked agent's p and m histories differ by exactly one event, the target is the true "
        "value in p and UNKNOWN in m, every shorter chain (all 2^(k-1), not only alternating) starting with the "
        "asked agent has identical targets in p and m, and the depth-(d-1) foil target in m is the true value")
    RES["targets"] = {"pairs_compared": n_cmp, "differ": n_bad, "examples": bad_examples}
    RES["semantics_violations"] = sem_bad
    RES["effective_depth"] = {"cases": len(depth_rows), "all_ok": ok_depth}

    # ---- PAER v1.1 ledger, rendered text vs independent information cell ----
    raw = [json.loads(l) for s in ("s1", "s2")
           for l in (ROOT / f"results/h8r_claude_{s}_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    paer = {(r["conversation"], r["probe"]): r for r in raw if r["conversation"].endswith("mPAER11")}
    fam_by = {f["family_id"]: f for f in fams}
    claims = false = incomplete = 0
    false_ex = []
    for (conv, probe), r in sorted(paer.items()):
        fam_id, dd, cell, _lay, src, *_ = conv.split("__")
        fam, d, source = fam_by[fam_id], int(dd[1:]), src[3:]
        M = O.Model(O.Spec(reports=fam["reports"], chain=O.DEPTH_CHAIN[d]))
        i = O.actual_world(M, fam["background"], d, cell)
        me = O.role_chain(probe[0], source)[0]
        C = [M.W[j] for j in M.cell(me, i)]
        K = lambda *ns: all(all(w.fate(n) in (1, None) for n in ns) and all(w.fate(n) is not None for n in ns)
                            for w in C)
        some_lost = lambda *ns: any(any(w.fate(n) == 0 for n in ns) or any(w.fate(n) is None for n in ns)
                                    for w in C)
        mixed = lambda n: {w.fate(n) for w in C} >= {0, 1}
        led = r["prompt"].split("Provenance ledger:\n", 1)[1].split("\nAlternative histories", 1)[0]
        corr_line = next(l for l in led.splitlines() if "Correction" in l)
        # the ordered chain events in the correction line
        events = re.findall(r"Reply observed: (yes|NO)|confirms such replies: confirmation observed: (yes|NO)"
                            r"|confirms such confirmations: confirmation observed: (yes|NO)"
                            r"|this last confirmation is not answered", corr_line)
        is_src = me == "s"
        # links: correction reply, then conf1..conf3; which ones the agent SENT
        sent_links = [n for n in ("conf1", "conf2", "conf3")[:O.DEPTH_CHAIN[d]]
                      if any(e[0] == "sent" and e[1] == n for e in M.W[i].local(me))]
        recv_links = [n for n in ("conf1", "conf2", "conf3") if any(e[0] == "recv" and e[1] == n
                                                                     for e in M.W[i].local(me))]
        part = sent_links + recv_links
        mentioned = set()
        k_sent = 0
        for e in events:
            claims += 1
            if e[0]:                                     # source: reply to its correction
                ok = K("corr") if e[0] == "yes" else some_lost("corr", "reply_corr")
            elif e[1]:                                   # recipient: confirmation of its reply = conf1
                mentioned.add("conf1")
                ok = K("reply_corr") if e[1] == "yes" else some_lost("reply_corr", "conf1")
            elif e[2]:                                   # a confirmation the agent sent, confirmed by the next
                link = sent_links[k_sent]
                k_sent += 1
                nxt = f"conf{int(link[-1]) + 1}"
                mentioned.update({link, nxt} if e[2] == "yes" else {link})
                ok = K(link) if e[2] == "yes" else some_lost(link, nxt)
            else:                                        # the last link, unanswered
                link = sent_links[k_sent]
                k_sent += 1
                mentioned.add(link)
                ok = mixed(link)
            if not ok:
                false += 1
                if len(false_ex) < 5:
                    false_ex.append(f"{conv} {probe}: {e}")
        # completeness: one sentence per confirmation link the agent sent, plus the sentence on the
        # reply to the correction (source: 'Reply observed'; recipient: 'confirms such replies')
        n_link_sentences = sum(1 for e in events if e[2] or not any(e))
        has_reply = any(e[0] for e in events) if is_src else any(e[1] for e in events)
        incomplete += (n_link_sentences != len(sent_links)) or not has_reply
    say(f"{'PASS' if false == 0 else 'FAIL'} PAER v1.1 ledger: {claims} factual sentences in {len(paer)} rendered "
        f"PAER11 prompts of H8-R re-checked against the independent information cell; {false} false")
    for x in false_ex:
        say("     " + x)
    say(f"{'PASS' if incomplete == 0 else 'FAIL'} PAER v1.1 ledger completeness: every confirmation link the asked "
        f"agent sent is described ({incomplete} prompts incomplete)")
    RES["paer11_ledger"] = {"prompts": len(paer), "sentences": claims, "false": false, "incomplete": incomplete,
                            "examples": false_ex}

    # ---- the propagation ladder (depth 5, cell m, every family and role) ----
    ladders, sigs = [], set()
    for fam in fams:
        for source in ("A", "B"):
            for d in (3, 5):
                M = O.Model(O.Spec(reports=fam["reports"], chain=O.DEPTH_CHAIN[d]))
                i = O.actual_world(M, fam["background"], d, "m")
                tr = M.trace(i, O.role_chain(probe_key(d, source), source), O.TRUE)
                ladders.append({"family": fam["family_id"], "source": source, "depth": d, "trace": tr})
                sigs.add((d, tuple(tuple(x["witness"]) for x in tr[:-1])))
    RES["ladders"] = ladders
    RES["ladder_witness_signatures"] = sorted([list(s) for s in sigs], key=str)
    say("INFO propagation ladder (witness lost link per level), distinct signatures over families and roles:")
    for d, sig in sorted(sigs):
        say(f"     d{d}: " + "  ->  ".join("+".join(x) for x in sig))
    ok = n_bad == 0 and sem_bad == 0 and ok_depth and false == 0 and incomplete == 0
    say("ALL PASS" if ok else "SOME CHECKS FAILED")
    (ROOT / "results/h8f_oracle_verification.json").write_text(json.dumps(RES, indent=1, default=list) + "\n",
                                                               encoding="utf-8")
    (ROOT / "results/h8f_oracle_verification.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
