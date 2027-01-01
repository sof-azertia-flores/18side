#include "junqi.h"

// Compiles unchanged as C11 or C++17. Replace both policies.
void act(void) {
    if (obs.phase == DEPLOY) {
        static const int board[30] = {
            5, 1, 8, 1, 7,
            3, 0, 9, 0, 6,
            1, 4, 0, 4, 3,
            2, 0,10, 0, 5,
            7,11, 6,10, 2,
           11,12,11, 2, 3
        };
        for (int i=0; i<30; ++i) out.setup[i]=board[i];
        return;
    }
    // All legal moves are supplied, including turns on rails by engineers.
    out.choice=0;
    for (int i=0; i<obs.nmove; ++i) {
        int dst=obs.moves[i].dst;
        if (obs.rank[dst]==FLAG) { out.choice=i; break; }
        if (obs.owner[dst]>=0) out.choice=i;
    }
}
