#ifndef JUNQI_H
#define JUNQI_H

/* ABI v1: wasm32, little endian. This header defines the two shared buffers.
   Include in exactly one translation unit. No libc, WASI or main required. */
#ifdef __cplusplus
extern "C" {
#endif

enum { NATIONS=18, NODES=567, MAX_MOVES=14150, FUEL=100000000 };
enum { DEPLOY, TURN };
enum { FACE, CROSS, AXIS, INVERSE };
enum { HIDDEN=-1, EMPTY=0, ENGINEER, PLATOON, COMPANY, BATTALION,
       REGIMENT, BRIGADE, DIVISION, ARMY, COMMANDER, BOMB, MINE, FLAG };
enum { PLAIN, CAMP, HQ, HUB };
enum { WALK=1, ATTACK_WINS, DEFENSE_WINS, BOTH_DIE, STUCK, FAULT };

typedef struct { int src, dst; } Move;
typedef struct { int s, src, dst, other, result, out, reveal; } Event;
typedef struct {
    int version, phase, mode, me, ply, limit, quiet, quiet_limit, salt;
    int team[NATIONS], alive[NATIONS], order[NATIONS];
    int xyz[NODES][3], terrain[NODES], degree[NODES], adj[NODES][8];
    int owner[NODES], rank[NODES];
    int nevent;
    Event events[NATIONS];
    int nmove;
    Move moves[MAX_MOVES];
} Observation;
typedef struct { int setup[30], choice; } Decision;

Observation obs;
Decision out;
void act(void);
#ifdef __cplusplus
}
#endif
#endif
