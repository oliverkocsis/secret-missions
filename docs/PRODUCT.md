# Secret Missions 1.0.0

## Purpose

Families and friends share one interactive terminal to receive private missions for an ordinary gathering. Players aged seven and up can participate with help reading. Players perform missions, judge success and keep score away from the screen.

## Starting and resuming

- Choose English, German, French, Dutch or Hungarian for the interface and missions. Enter defaults to Hungarian. New games support 2–20 players by default.
- The organizer uses an authenticated local Codex CLI. For N players, generate exactly N easy, N medium and N hard missions in one request. Validate the entire pool before creating the game. Allow up to three attempts and offer a retry after failure.
- Resume by saved game ID. Preserve the language, registrations, review status and assignments across restarts. Resuming and viewing existing assignments require no generation.

## Registration and mission review

Show registered names on the menu. Ask each player to keep the screen private. Trim names and compare them using Unicode normalization and case folding. Reject empty names, control characters and reserved commands. A returning player can view their existing set without occupying another slot. Players sharing a name choose distinct nicknames.

Assign one available mission from each tier at random and save before display. Never reuse an assignment. A player can keep the set or enter one or more mission numbers to replace. For each selected slot, request one fresh mission from the game's model at an easier, similar or harder challenge within the same tier. Points stay fixed. Compare replacements locally against current and rejected missions. Save the batch before revealing it. A failed batch leaves the previous set intact.

Pressing Enter on the review screen accepts all three missions permanently. An interrupted review can be resumed. After acceptance, lookup is read-only. Hide missions before passing the device and on exit. Unknown names do not change game state.

## Play and scoring

Missions should be short, distinct and observable, suitable for children, and achievable with the actual group size. Avoid danger, humiliation, unwanted contact, sensitive information and special equipment. Every participant may decline. Players may steer conversations without revealing their objective or directly requesting the target behavior.

Easy earns 1 point, medium 2 and hard 3. Players may agree to award 2 points for a correct guess and deduct 1 point for an incorrect accusation. The game does not track completion, accusations, timing, scores or winners.

## Privacy and limitations

Names provide honor-system access. Keep one local plain-text JSON save per game. Never send names or existing assignments to Codex. Clear the screen and scrollback where supported. Terminal history, recordings and direct file access can reveal missions. Automatic checks cannot guarantee semantic uniqueness, relative difficulty or suitability for every group. Players can replace unsuitable tasks before acceptance or skip them during play.

See the [playing guide](PLAY.md) for controls and recovery.
