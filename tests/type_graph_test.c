#include "cinder.h"

#include <stdio.h>

int main(void) {
    enum { COUNT = 300 };
    CinderType nodes[COUNT] = {0};
    CinderField edges[COUNT][2] = {0};
    CinderType flexible = {.kind = TYPE_ARRAY, .complete = false};
    CinderType scalar = {.kind = TYPE_INT, .complete = true};
    CinderType pointer = {.kind = TYPE_POINTER, .complete = true, .base = &nodes[0]};

    for (size_t i = 0U; i < COUNT; ++i) {
        nodes[i].kind = i % 2U == 0U ? TYPE_STRUCT : TYPE_UNION;
        nodes[i].complete = true;
        nodes[i].fields.data = edges[i];
        nodes[i].fields.len = 1U;
        edges[i][0].type = i + 1U < COUNT ? &nodes[i + 1U] : &flexible;
    }
    if (!cinder_type_contains_flexible(&nodes[0])) {
        fputs("Deep aggregate lost its flexible descendant\n", stderr);
        return 1;
    }
    /* Shared descendants are ordinary graph nodes, not duplicated subtrees. */
    for (size_t i = 0U; i + 1U < COUNT; ++i) {
        nodes[i].fields.len = 2U;
        edges[i][1].type = &nodes[i + 1U];
    }
    edges[COUNT - 1U][0].type = &scalar;
    if (cinder_type_contains_flexible(&nodes[0])) return 2;
    edges[COUNT - 1U][0].type = &flexible;
    if (!cinder_type_contains_flexible(&nodes[0])) return 3;

    /* An unfinished graph can retain a cycle during diagnostic recovery. */
    edges[COUNT - 1U][0].type = &nodes[0];
    if (cinder_type_contains_flexible(&nodes[0])) return 4;
    nodes[COUNT - 1U].fields.len = 2U;
    edges[COUNT - 1U][1].type = &flexible;
    if (!cinder_type_contains_flexible(&nodes[0])) return 5;
    if (cinder_type_contains_flexible(&pointer)) return 6;
    nodes[0].complete = false;
    if (cinder_type_contains_flexible(&nodes[0])) return 7;
    puts("Aggregate graph: deep, shared, cyclic, flexible and opaque controls passed");
    return 0;
}
