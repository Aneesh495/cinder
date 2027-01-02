#include "cinder.h"

#include <stdio.h>
#include <string.h>

static void fixture(CinderMachineObject *object) {
    cinder_machine_init(object);
    cinder_bytes_put8(&object->text, 0xc3U);
    cinder_bytes_put64(&object->data, 42U);
    cinder_bytes_put64(&object->rodata, 7U);
    object->bss_size = 8U;
    char *name = cinder_strndup("entry", 5U);
    size_t offset = 0U, size = 1U;
    bool global = true;
    cinder_vec_push((CinderVec *)&object->defined_symbols, &name);
    cinder_vec_push((CinderVec *)&object->symbol_offsets, &offset);
    cinder_vec_push((CinderVec *)&object->symbol_sizes, &size);
    cinder_vec_push((CinderVec *)&object->symbol_globals, &global);
    CinderDataSymbol data = {cinder_strndup("datum", 5U), 1U, 0U, 8U, true};
    cinder_vec_push((CinderVec *)&object->data_symbols, &data);
}

static bool mark(const char *path) {
    FILE *stream = fopen(path, "wb");
    if (stream == NULL) return false;
    bool ok = fwrite("prior-artifact", 1U, 14U, stream) == 14U;
    return fclose(stream) == 0 && ok;
}

static bool unchanged(const char *path) {
    char bytes[15] = {0};
    FILE *stream = fopen(path, "rb");
    if (stream == NULL) return false;
    size_t size = fread(bytes, 1U, sizeof(bytes), stream);
    bool ok = fclose(stream) == 0;
    return ok && size == 14U && memcmp(bytes, "prior-artifact", 14U) == 0;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    for (unsigned mutation = 0U; mutation < 12U; ++mutation) {
        CinderMachineObject object; fixture(&object);
        CinderDiagnostics diags; cinder_diags_init(&diags);
        CinderDataSymbol *data = &object.data_symbols.data[0];
        switch (mutation) {
            case 0U: object.symbol_offsets.data[0] = 2U; break;
            case 1U: object.symbol_sizes.data[0] = SIZE_MAX; break;
            case 2U: data->section_kind = 0U; break;
            case 3U: data->section_kind = 4U; break;
            case 4U: data->offset = 1U; break;
            case 5U: data->section_kind = 2U; data->size = 9U; break;
            case 6U: data->section_kind = 3U; data->offset = SIZE_MAX; break;
            case 7U: object.symbol_offsets.len = 0U; break;
            case 8U: object.symbol_sizes.len = 0U; break;
            case 9U: object.symbol_globals.len = 0U; break;
            case 10U: object.symbol_sizes.data[0] = 0U; break;
            case 11U: data->size = SIZE_MAX; break;
            default: return 2;
        }
        if (!mark(argv[1])) return 2;
        int rejected = cinder_write_elf64(&object, argv[1], &diags);
        bool correct = rejected != 0 && diags.errors != 0U && unchanged(argv[1]);
        object.symbol_offsets.len = 1U; object.symbol_sizes.len = 1U; object.symbol_globals.len = 1U;
        cinder_machine_destroy(&object); cinder_diags_destroy(&diags);
        if (!correct) {
            fprintf(stderr, "ELF contract mutation %u was not rejected before publication\n", mutation);
            (void)remove(argv[1]);
            return 1;
        }
    }
    for (unsigned section = 1U; section <= 3U; ++section) {
        CinderMachineObject object; fixture(&object);
        CinderDiagnostics diags; cinder_diags_init(&diags);
        object.data_symbols.data[0].section_kind = section;
        int result = cinder_write_elf64(&object, argv[1], &diags);
        bool correct = result == 0 && diags.errors == 0U;
        cinder_machine_destroy(&object); cinder_diags_destroy(&diags);
        if (!correct) return 1;
        FILE *stream = fopen(argv[1], "rb");
        if (stream == NULL) return 1;
        unsigned char magic[4]; size_t count = fread(magic, 1U, sizeof(magic), stream);
        if (fclose(stream) != 0 || count != 4U || memcmp(magic, "\177ELF", 4U) != 0) return 1;
    }
    (void)remove(argv[1]);
    puts("ELF contract: twelve malformed symbol inventories rejected; three valid sections published");
    return 0;
}
