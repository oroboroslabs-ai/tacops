# P2P Key2Key Manual (Beta)

TacOps P2P is a browser-to-browser chat with its own session-local encryption.
It is **beta**: the interface, signaling, key exchange, and message sealing are
implemented; real-world NAT/firewall behavior still needs wider testing.

## 1. What it is

- A room-code chat between two people.
- The server relays only SDP offers/answers. Chat messages never pass through it.
- Each session generates an ECDH P-256 keypair, exchanges public keys over the
  data channel, and derives its own **four-layer HKDF-SHA256** key for AES-256-GCM.
- The UI shows a safety code so the two people can compare it out of band.

It is not a hosted messenger, not a group chat, and not an anonymity tool.

## 2. Requirements

- A modern browser with WebCrypto (Chrome, Edge, Firefox).
- Both people open TacOps from the same local server, or reachable instances.
- UDP allowed through the local firewall for WebRTC.
- LAN + public STUN by default. A TURN relay is needed for strict/symmetric NATs.
- The room code; no account or password.

## 3. Open it

Run TacOps and open:

```
http://127.0.0.1:8898/p2p
```

From the TacOps dashboard, use the **P2P BETA** link.

## 4. Host a room

1. Click **Create room**.
2. Wait for the 6-character code (for example `H9FU42`).
3. Click **Copy link** and send it to the other person, or send the code.
4. The status moves from **creating** to **waiting for peer**.
5. Keep the tab open.

The host waits for the guest's answer, then establishes the data channel.

## 5. Join a room

1. Enter the 6-character code, or open the copied `?room=CODE` link.
2. Click **Join room**.
3. The browser fetches the host offer, creates an answer, and posts it.
4. When the data channel opens, both sides exchange public keys.

Status goes:

```
connecting → connected → quad-layer key ready
```

## 6. Verify the key

When the key is ready, the chat unlocks and shows:

- **Your key** — a short fingerprint of your session public key.
- **Safety code** — derived from both public keys.
- **Session** — the room code.

Compare the safety code with the other person over a separate channel (voice,
in person). If it differs, disconnect; do not send secrets.

## 7. Send messages

1. Type in **Encrypted message**.
2. Press Enter or **Send**.
3. Each message gets a fresh 96-bit AES-GCM nonce.
4. The room code and sequence number are bound as associated data.
5. The ciphertext is sent over the WebRTC data channel.

Messages are not written to the TacOps server or to disk. Closing the tab ends
the session.

## 8. TURN for strict NATs

If both peers show **ICE failed**:

1. Open **TURN relay (optional)**.
2. Enter a TURN URL (`turn:host:3478`), username, and password.
3. Click **Save TURN**.
4. Reset and create/join a new room.

There is **no bundled TURN server**. Use your own TURN service. Without TURN,
some corporate, mobile, or symmetric-NAT networks will not connect.

## 9. Troubleshooting

**Room not found** — the host may not have created the offer yet, or the room
expired (15 minutes). Create a new room.

**Waiting for peer** — the guest has not joined, or the answer was not posted.

**ICE failed** — UDP/firewall blocked, or both peers are behind strict NATs. Allow
the browser through the firewall or add TURN.

**Safety code differs** — stop. The signaling path or peer key is not the one you
expect.

**WebCrypto unavailable** — use a current browser over `http://127.0.0.1` or HTTPS.
Some browsers restrict WebCrypto on insecure origins.

**Key stays on “waiting for key”** — the data channel is open but the key message
did not arrive. Reset both sides and make a new room.

## 10. Security model

- **Key exchange:** ECDH P-256, ephemeral per session.
- **Schedule:** HKDF-SHA256, four labelled layers, session-specific salt.
- **Messages:** AES-256-GCM, random nonce per message.
- **AAD:** `p2p:room:sequence`.
- **Transport:** WebRTC DTLS/SCTP; the server sees SDP candidates, not messages.
- **Keys:** memory only; no server storage, no at-rest key file.
- **Safety code:** out-of-band comparison of both public keys.

Limits:

- The local signaling server could be compromised; compare the safety code.
- No account identity or signature binds the peer to a real person.
- No multi-party rooms, file transfer, offline delivery, or message history.
- No anti-replay beyond sequence/AAD checks in the UI; treat it as a live session.
- ICE/STUN exposes network candidates to the peer and signaling server.
- Beta software; do not use for life-critical or high-value secrets yet.

## 11. Beta status

P2P is marked **BETA** because:

- NAT traversal is environment-dependent.
- The TURN path is user-supplied and not tested in every network.
- The interface and signaling API may change.
- There is no independent security audit.

Use it, test it, report failures with browser, network type, and whether TURN was
used. Do not include room codes, keys, or message contents in a public issue.

## 12. Links

- Source: https://github.com/oroboroslabs-ai/tacops
- P2P UI: `/p2p`
- Manual: this file
- Security: `SECURITY.md`
- Licence: AGPL-3.0-only
