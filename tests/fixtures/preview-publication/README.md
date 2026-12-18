These C++ excerpts are text inputs for the historical preview transform tests.
They retain the original edit anchors and representative surrounding code so
the tests can reverse each transformation and detect unrelated changes.

The `membership` fixtures are excerpts of the original provider test declarations
and the byte-exact fixture generator used by the frozen correctness protocol.
They allow offline verifier tests to remain independent of later provider test
additions without altering the historical protocol or its required membership.
