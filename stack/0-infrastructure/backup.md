# Backup: from a volume to an immutable offsite copy

*State of 2027-01-01. The rule since September 2026: every volume that holds application data gets the full chain,
and every stage is watched from outside the cluster. There are no criticality tiers.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/backup-chain-dark.svg">
  <img alt="Flow diagram of the backup chain. In the cluster: application volumes on Longhorn, Postgres databases, and the document database. Local: Longhorn snapshots daily with three generations, and a second disk with a nightly copy of the offsite backups and an etcd snapshot. Offsite in object storage (Backblaze B2): Longhorn native backups daily with fourteen generations; hourly logical dumps under a thirty-day object lock; and for the document database a write-ahead-log stream with a recovery point of about one minute, an hourly verified dump and a daily full set that is immutable for thirty days. On the right the checks: a watchdog outside the cluster that asks how old the newest object is per bucket, a sentinel that checks row counts every fifteen minutes, and two restore drills." src="../../assets/diagrams/backup-chain-light.svg" width="100%">
</picture>

## The stages

| Stage | What | Schedule and retention | Where |
|---|---|---|---|
| Local snapshots | Longhorn copy-on-write snapshots | daily, 3 generations; cache volumes every 8 hours | the node's own disk |
| Volume backups | Longhorn native backups, incremental | daily, 14 generations | offsite object storage ([Backblaze B2](https://www.backblaze.com/cloud-storage)) |
| Logical dumps | `pg_dump` of every Postgres instance | hourly | a second bucket with object lock, 30 days |
| Second local copy | the offsite volume backups again, plus an etcd snapshot through the Talos API | nightly; 30 etcd snapshots kept | a second disk in the cluster |
| Three-stage chain for the document database | (a) a continuous write-ahead-log stream, pushed every minute including the partial segment; (b) an hourly dump that is verified before upload; (c) a daily full set with checksums uploaded last | recovery point about 1 minute; 24 hourly dumps; daily sets locked for 30 days | three buckets, three keys, three schedules |

The reading in 3-2-1 terms: live data, a local snapshot and a second local disk, an offsite copy, and an immutable
thirty-day set on top.

## Design decisions

- **No second backup tool.** Velero and restic were rejected on purpose (August 2026). GitOps already restores the
  objects and Longhorn already backs up the volumes. A third system would only duplicate both.
- **Two kinds of bucket.** Longhorn's backups go to a bucket without object lock, because its client sends no
  content checksum header and object lock cannot be switched off once set. The dumps and the daily sets go to
  buckets with object lock.
- **A key that cannot delete.** The daily full set is written with a key that has no delete right, into a bucket
  that keeps every set for thirty days. Not even the key that wrote it can remove it.
- **Least privilege all the way down.** The role that takes etcd snapshots can only take snapshots. The watchdog's
  key can only list. Each stage has its own secret path.
- **Never drop the replication slot automatically.** The WAL watchdog warns at 1 GiB of lag and raises an alarm at
  4 GiB, and leaves the decision to a person.

## How each stage is checked

A backup job that reports "complete" has proven nothing. Three independent checks exist because of that sentence.

- **A watchdog outside the cluster.** A small board that is not part of the cluster asks the object store directly,
  every hour, how old the newest object is per bucket and prefix. The limits run from fifteen minutes (the WAL
  stream) to twenty-six hours (volume backups). The cluster cannot tell it that everything is fine.
- **A data-loss sentinel.** Every fifteen minutes it counts rows in core tables and fails loudly if a database that
  must hold data is empty. It was built after a volume was re-created empty and the hourly dump kept faithfully
  backing up an empty database for three days (August 2026): small, punctual, green, and worthless.
- **A coverage script.** It exits non-zero if any bound volume claim has no offsite backup younger than twenty-six
  hours. The night watch reads its verdict.

## Restore drills

| Date | What | Result |
|---|---|---|
| 2026-08-27 | pilot: a test volume backed up offsite and restored into a new volume | checksums identical in three runs |
| 2026-11-07 | a 4.15 GB database volume restored from offsite | about 9 minutes; Postgres crash recovery succeeded; exact row counts matched production (for example 18,989 embedding rows) |

The drill taught one thing no manual says loudly. In this Longhorn version only a storage-class parameter triggers a
restore from backup; the annotation on the claim does not. Every drill therefore gets its own dated storage class and
an isolated namespace with egress blocked.

One outage is part of the record, too. When the object store was unreachable for forty minutes in September, all
five mechanisms failed and then healed by themselves, with no gap in the WAL. The lesson was not the outage. It was
that nothing had said a word while it lasted, and that is what the outside watchdog is for.

## Next

- etcd and secret-store snapshots offsite.
- A restore probe per stage that runs on a schedule.
- A ticket channel for the outside watchdog.
- The [offline knowledge corpus](../2-apps-and-data/knowledge-adapters.md#next) will use the same chain.
