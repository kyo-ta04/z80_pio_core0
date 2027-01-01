//
// cpm_disk_config.h: CP/M drive geometry shared by Core0/Core1
//
// Drive A: 256 KiB virtual floppy on QMI flash (IBM 3740 geometry).
// Drive B: 650 KB virtual disk on QMI flash (HI-TECH C image).
// Drive C: 650 KB virtual disk on QMI flash (same geometry as B).
// Drive J: 256 KiB RAM disk in SRAM (volatile).
//
// All drives use 128-byte sectors, 26 sectors per track.
// Drive J has 2048 sectors, so its last track (78) is partial:
// LBA range checks must accompany the track check.
//

#ifndef CPM_DISK_CONFIG_H
#define CPM_DISK_CONFIG_H

#include <stdbool.h>
#include <stdint.h>

#define CPM_DRIVE_A 0u
#define CPM_DRIVE_B 1u
#define CPM_DRIVE_C 2u
#define CPM_DRIVE_J 9u

#define CPM_SECTOR_SIZE        128u
#define CPM_SECTORS_PER_TRACK  26u

#define CPM_TRACKS_A 77u
#define CPM_TRACKS_B 200u
#define CPM_TRACKS_C 200u
#define CPM_TRACKS_J 79u

#define CPM_RAM_DISK_SIZE (256u * 1024u)
#define CPM_RAM_DISK_SECTORS (CPM_RAM_DISK_SIZE / CPM_SECTOR_SIZE)

static inline bool cpm_drive_valid(uint8_t drive) {

    return drive == CPM_DRIVE_A ||
           drive == CPM_DRIVE_B ||
           drive == CPM_DRIVE_C ||
           drive == CPM_DRIVE_J;
}

static inline uint8_t cpm_drive_tracks(uint8_t drive) {

    switch (drive) {

    case CPM_DRIVE_A:
        return CPM_TRACKS_A;

    case CPM_DRIVE_B:
        return CPM_TRACKS_B;

    case CPM_DRIVE_C:
        return CPM_TRACKS_C;

    case CPM_DRIVE_J:
        return CPM_TRACKS_J;

    default:
        return 0u;
    }
}

#endif // CPM_DISK_CONFIG_H
