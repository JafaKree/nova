from nova import ears


def test_main_wires_mic_ears_and_kokoro_mouth_to_the_voice_loop(monkeypatch, capsys):
    seen = {}

    def fake_run_voice(graph, listener, mouth, thread_id=None):
        seen.update(graph=graph, listener=listener, mouth=mouth, thread_id=thread_id)
        raise KeyboardInterrupt

    monkeypatch.setattr(ears, "start_session", lambda: ("graph", "t1"))
    monkeypatch.setattr(ears, "mic_frames", lambda device: iter(()))
    monkeypatch.setattr(ears, "run_voice", fake_run_voice)

    ears.main()

    assert seen["graph"] == "graph" and seen["thread_id"] == "t1"
    assert isinstance(seen["listener"], ears.MicEars)
    assert isinstance(seen["mouth"], ears.KokoroMouth)
    assert "Bye for now." in capsys.readouterr().out
