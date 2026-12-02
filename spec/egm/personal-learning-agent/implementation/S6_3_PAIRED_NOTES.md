# S6.3 Paired study notes

This evaluation slice pairs one Windows helper with one native account and workspace. The device owner chooses an ordinary local NTFS directory and supplies the helper's private directory on the same volume. Both directories are disposable for this exercise. The helper proposes creating **study-notes-copy.txt** from **study-notes.txt**. It reads at most 64 KiB, and the owner review contains the file identities and digest without the file contents.

## Run the synthetic exercise

The server and device helper share the validated copy proposal and signed receipt formats in
`deeptutor.responsibility_protocol`. The helper owns the Windows file operations and copy
journal. It can start independently of the server's application and service packages.

1. Prepare separate disposable directories for the helper's private state and the grant. Put a sample **study-notes.txt** in the grant. Keep real accounts and directories outside the evaluation environment.
2. In the repository's Python environment, run the paired helper module with the local paths the device owner chose.

   ~~~powershell
   python -m deeptutor.workers.paired_notes pair --private-directory <private> --grant-directory <grant>
   ~~~

3. Use the current responsibility evaluation effects binding. Add one **document.update** target named **test-aven-paired-notes** for the test account, with a null audience. Set **paired_notes** to the test account ID, workspace ID (empty for that account's personal workspace) and an unused local TCP port in **account_id**, **workspace_id** and **port**.
4. The operator writes **provider.json** in the private directory with **account**, **workspace**, **receiver**, **port** and **key**. Use the effects receiver ID as the receiver and use the hexadecimal result of **paired_notes.provider_key** with the synthetic master receiver key, receiver ID, account and workspace. The helper holds only the scoped provider key. Start it with **python -m deeptutor.workers.paired_notes serve --private-directory <private>**.
5. In the test account's Responsibilities record, open the action request and select **Copy study notes on a paired device**. Stage this file copy and inspect the exact source, destination, and revision. Prepare it for review. When the preparation worker has adopted the exact proposal, approve the review to create the copy. Use the original operation's outcome check if the receipt is delayed. Use **Revoke directory grant** from the same request surface to withdraw the device's directory grant.
6. Shut down the disposable helper and the evaluation environment after the experiment.

The helper preserves its original account, workspace, receiver, device and key fingerprint across restart. It records the staging file identity before the create-only rename. A second helper can revoke the grant between preparation and publication. The publisher locks the grant again, checks its original generation, and renames the verified open staging file while holding that lock. Revocation clears the verified abandoned private staging file and preserves its operation record.

An outcome check sends the original operation identity and a lookup ID. It never sends the proposal or opens a new mutation. A committed receipt remains recoverable after withdrawal, even when the grant directory is gone. For an interrupted publication, the helper returns the original receipt only if the current grant and the destination's file identity and revision still witness publication. Otherwise the outcome remains unknown. The canonical effects owner consumes the review and owns the operation and its recovery.

The loopback helper runs as an independent process on the same machine in this evaluation. A separate physically paired device, remote transport, and a hosted or multi-user rollout need their own qualification.
