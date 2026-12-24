"""Ways a witness file gets damaged in ordinary use."""
import multiprocessing

from moth_runner import Throttle, Witness
from moth_runner.cli import main


def _write(path, start):
    w = Witness(path)
    start.wait()  # both have loaded the same (empty) tail
    for i in range(100):
        w.refusal(f"r{i}")


def test_two_writers_do_not_fork_the_chain(tmp_path):
    path = tmp_path / "w.jsonl"
    ctx = multiprocessing.get_context("spawn")
    start = ctx.Barrier(2)
    procs = [ctx.Process(target=_write, args=(path, start)) for _ in range(2)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    assert Witness(path).verify() == (True, [])
    assert len(Witness(path).rows) == 200


def test_lost_trailing_newline_does_not_glue_rows(tmp_path):
    path = tmp_path / "w.jsonl"
    Witness(path).refusal("a")
    path.write_bytes(path.read_bytes().rstrip(b"\n"))
    Witness(path).refusal("b")
    assert Witness(path).verify() == (True, [])


def test_torn_and_junk_lines_are_reported_not_crashed(tmp_path):
    path = tmp_path / "w.jsonl"
    Witness(path).refusal("a")
    for junk in (b'{"a', b"null\n", b'{"row_hash":"zz","chain_hash":"zz"}\n'):
        good = path.read_bytes()
        path.write_bytes(good + junk)
        assert main(["verify", str(path)]) == 1
        path.write_bytes(good)


def test_verify_and_signals_refuse_a_missing_file(tmp_path):
    path = str(tmp_path / "nope.jsonl")
    assert main(["verify", path]) == 2
    assert main(["signals", path]) == 2


def test_contraction_at_the_floor_records_the_real_window(tmp_path):
    w = Witness(tmp_path / "w.jsonl")
    w.refusal("a")
    w.rows[0]["reason"] = "tampered"
    assert Throttle(window=1).decide(w)[2] is False
    assert (w.rows[-1]["window_before"], w.rows[-1]["window_after"]) == (1, 1)
