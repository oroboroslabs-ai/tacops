# Privacy

TacOps runs locally and does not include analytics, telemetry, or a remote account
system.

- Groups, posts, identities, and vaults live in the local data folder.
- Native video players load from TikTok, YouTube, or Google Drive; those providers
  may receive normal request metadata.
- Platform connectors store a local cover label in this build. OAuth/token
  exchange is not wired into the HTML release.
- Removing a group deletes the local folder and vault; copies already sent to a
  relay are not deleted.

Back up the data folder if you need to retain local groups.
