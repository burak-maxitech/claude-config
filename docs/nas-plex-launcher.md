# Synology NAS: Claude Code and on-demand Plex

The DSM host wrapper in `.claude/scripts/nas-cc.sh` manages the installed
`PlexMediaServer` package around the existing `claude-code` Docker launcher.
Windows/macOS launchers are unchanged. Do not run this wrapper under `sudo`;
it elevates individual DSM package and Docker commands as needed.

## Deploy on the NAS

Close pre-existing Claude Code sessions before the first test. From the DSM
SSH shell (not from inside the container), pull the reviewed commit:

```sh
sudo docker exec -u node claude-code git -C /workspace/claude-config pull --ff-only
command -v flock curl synopkg
sh -n /volume1/docker/claude-code/projects/claude-config/.claude/scripts/nas-cc.sh
sh /volume1/docker/claude-code/projects/claude-config/.claude/scripts/tests/test-nas-cc.sh
```

The mock tests need `flock` and a non-root shell; they do not touch real Plex.
If `flock` is missing, do not enable automated Plex management until it is
available. Test the launcher directly before installing the aliases:

```sh
sh /volume1/docker/claude-code/projects/claude-config/.claude/scripts/nas-cc.sh horowell
```

Check that no one is streaming when testing. Verify Plex is stopped during
the session and running again after exit in Package Center. Then append the
following two aliases **once** at the end of `~/.profile`, replacing the old
NAS `cc` alias (the last definition wins):

```sh
alias cc='sh /volume1/docker/claude-code/projects/claude-config/.claude/scripts/nas-cc.sh'
alias plex='sh /volume1/docker/claude-code/projects/claude-config/.claude/scripts/nas-cc.sh plex'
```

Run `. ~/.profile` to activate them. The Windows shortcut and Termius need no
changes. To roll back, remove these two alias definitions and restore the old
`alias cc='sudo docker exec -it -u node claude-code bash -ic cc'`.

## Daily use

- `cc` or `cc horowell`: gracefully stop Plex only if the local server
  confirms zero playback sessions; then use the existing project workflow.
- `cc --keep-plex [project]`: leave the current Plex state unchanged when
  entering the session. This does not start Plex if it is already stopped.
- `plex status`: report the package status and pending automatic restore.
- `plex on`: manually start Plex, even during a Claude session.
- `plex off`: stop Plex only when playback is confirmed idle.

The wrapper uses the official Plex `/status/sessions` endpoint on loopback.
If Plex requires a token, the wrapper tries the DSM 7 default Preferences.xml
location; the token is sent as a header only to the local server and is never
stored in Git, printed, or passed as a curl argument. An unavailable API,
different data path, unrecognized response, or active stream leaves Plex on.
There is a small race between the status check and stopping Plex: a new stream
could start in that interval. Use `--keep-plex` when expecting playback.

Concurrent wrapper invocations use kernel file locks, with state private to
the DSM login under `~/.cc-nas-plex`. Plex is restored only when the last
tracked session exits and the container has no other processes beyond its
idle init/sleep. Plex that was already stopped is not started automatically.
Manual `plex on` overrides a pending restoration. Existing, unmanaged
container sessions may defer a restart; close them and run `plex on`.

The existing `sudo` policy is unchanged: after a long session, DSM may ask
for a password to restart Plex. Abrupt disconnect, power loss, a failed
package start, or an untracked process may leave a pending restore marker.
Use `plex status` and `plex on` to recover. No background root service or
passwordless sudo rule is installed.
