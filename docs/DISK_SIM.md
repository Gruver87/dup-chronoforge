# Disk sim lite

In-process block device for **observation** of write → flush → crash → reopen.

```bash
chronoforge disk-sim --writes 0:hello --flush
chronoforge disk-sim --writes 0:lost --no-flush
```

| Modeled | Not modeled |
|---------|-------------|
| volatile cache + durable store | real `fsync` / FUA |
| `flush` promotes cache→durable | journaling / WAL |
| crash `drop_pending` | SSD FTL / torn sectors |
| reopen reads durable only | `O_DIRECT` / mmap |

`fidelity=model`. `ready=false`. Gap `disk_durability` = **lite**.
