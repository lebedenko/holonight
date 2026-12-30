# PulseAudio stream removals

Build and install [System Services](../../holonight-system-services/docs/sdd/service-recovery.md)
before building Shell. PulseAudio emits one `streamRemovedByType(AudioStreamType, uint32_t)`
signal per removal. Playback and recording streams can share an ID. The controller
routes `SinkInput` to playback and `SourceOutput` to recording. Shell groups applications
from playback rows, and its QML test fixture uses the typed playback removal slot.

Run the [Shell audio model tests](../../holonight-shell/tests/test_audio_application_model.cpp)
and the [grouped audio popup test](../../holonight-shell/tests/qml/tst_AudioPopupRedesign.qml).
The model regression removes colliding streams in both orders and checks that the
surviving row stays valid. Run `task check:integration` at the umbrella root to test
the committed component revisions together.
