// SPDX-License-Identifier: Apache-2.0
// Put InferSSD's layer-plan.h (ad6ceedb, engine/ggml/src/ggml-ssd/place)
// beside this file. No model, device, or disk reads enter the cost model.
#include "layer-plan.h"
#include <cstdio>

// Chapter 04. One CPU expert, no competing work. The API takes microseconds.
static bool check_overlap() {
    for (int arrival_ms = 2; arrival_ms <= 10; ++arrival_ms) {
        ssd_place_lanes lanes{};
        ssd_place_expert expert{};
        expert.cpu = 5000;
        expert.early_ready = 2000;
        expert.ready = lanes.reads_end = arrival_ms * 1000;
        const double wait = ssd_place_ring_time(lanes, &expert, 1, nullptr);
        expert.early = 4000;
        const double staged = ssd_place_ring_time(lanes, &expert, 1, nullptr);
        if (wait != (arrival_ms + 5) * 1000 || staged != (std::max(6, arrival_ms) + 1) * 1000) {
            std::fprintf(stderr, "Overlap mismatch at down=%d ms\n", arrival_ms);
            return false;
        }
        std::printf("down=%d ms  wait=%.0f ms  staged=%.0f ms\n",
                    arrival_ms, wait / 1000, staged / 1000);
    }
    std::puts("PASS: 9 arrival times");
    return true;
}

int main() {
    if (!check_overlap()) { return 1; }

    // Chapters 05 and 07. A different experiment, without any disk reads.
    ssd_place_table model{};
    model.cpu_one_us = 100;
    model.vector.device.expert_us = 10;
    ssd_place_item items[4]{};
    for (auto & x : items) {
        x.routes = 1;
        x.mb = 1;
        x.locked = x.movable = x.needs_slot = true;
    }

    int cases = 0;
    std::puts("us/MB slots moved cpu_us gpu_end_us layer_us");
    for (int slots = 0; slots <= 4; ++slots) {
        ssd_place_limits limits{};
        limits.slots = slots;
        for (int rate = 1; rate <= 450; ++rate) {
            model.locked_us_per_mb = rate;
            const auto p = ssd_place_layer(model, 1, 8, items, 4, limits);
            // Independent oracle for four identical, ready, host-resident experts.
            int best = 0, end = 400;
            for (int k = 1; k <= slots; ++k) {
                const int finish = std::max(100 * (4 - k), k * (rate + 10));
                if (finish < end) {
                    best = k;
                    end = finish;
                }
            }
            if (p.moved.size() != static_cast<std::size_t>(best) || p.time != end ||
                p.cpu != (4 - best) * 100 || p.gpu_lane != best * (rate + 10)) {
                std::fprintf(stderr, "Mismatch at slots=%d rate=%d: expected %d/%d, got %zu/%.0f\n",
                             slots, rate, best, end, p.moved.size(), p.time);
                return 1;
            }
            if ((slots == 4 && (rate == 1 || (rate >= 14 && rate <= 16) || rate == 50 || rate == 100 ||
                                rate == 140 || rate == 390 || rate == 450)) ||
                (slots == 1 && rate == 100)) {
                std::printf("%5d %5d %5zu %6.0f %10.0f %8.0f\n",
                            rate, slots, p.moved.size(), p.cpu, p.gpu_lane, p.time);
            }
            ++cases;
        }
    }
    std::printf("PASS: %d predicted placements\n", cases);
}
