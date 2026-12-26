// A second Leduc solver for the overthink project. Written by another instance of Claude, in a separate
// conversation, from the plan's words alone. It shares no code with the project's own solver.
//
//   cc -O3 -DR=6 -o second6 second_solver.c -lm        (R is the number of card ranks, 3 to 20)
//
//   ./second6 once   FIRST LAST STEPS    seed, passes, loss without thinking, loss with simple thinking once per hand
//   ./second6 moves  FIRST LAST STEPS    seed, passes, without, simple every move, resolving once, resolving every move
//   ./second6 repair FIRST LAST STEPS    seed, passes, without, simple every move, the same with the trained answer
//                                        at the last fold or call, the same with the trained answer everywhere else
//   ./second6 starts FIRST LAST KIND     seed, passes, loss without thinking, for one kind of first pass:
//                                        1 every hand its own random mix, 2 one random mix for all hands of a spot,
//                                        3 every hand its own random move
//
// Loss is in chips per hand against a perfect opponent, averaged over both seats. FIRST to LAST are random
// starts (seeds). Seed 0 is the usual start, with all regrets at zero.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#ifndef R
#define R 3  // card ranks, two suits each
#endif
#define MAXN 4096
enum { TERM, DEC, CHANCE };
typedef struct { int type, player, nact, child[R > 3 ? R : 3], act[3], size; double U[R][R]; } Node;
typedef double Strat[MAXN][R][3];
static Node nd[MAXN];
static int nn;
static double P3[R][R][R], P2[R][R], ONE[R];

static double cw(int i, int j, int p) { return p >= 0 ? P3[i][j][p] : P2[i][j]; }
static int strength(int r, int p) { return r == p ? 100 : r; }
static int build(int round, int pub, int pl, int raises, int checks, double c0, double c1);
static int fold_node(int folder, double c0, double c1, int p) {
  int n = nn++; nd[n].type = TERM;
  for (int i = 0; i < R; i++) for (int j = 0; j < R; j++) nd[n].U[i][j] = cw(i, j, p) * (folder == 0 ? -c0 : c1);
  nd[n].size = 1; return n;
}
static int round_end(int round, int pub, double c) {
  int n = nn++;
  if (round) {
    nd[n].type = TERM; nd[n].size = 1;
    for (int i = 0; i < R; i++) for (int j = 0; j < R; j++) {
      int a = strength(i, pub), b = strength(j, pub);
      nd[n].U[i][j] = cw(i, j, pub) * (a > b ? c : a < b ? -c : 0);
    }
    return n;
  }
  nd[n].type = CHANCE; nd[n].nact = R;
  for (int p = 0; p < R; p++) { int ch = build(1, p, 0, 0, 0, c, c); nd[n].child[p] = ch; }
  nd[n].size = nn - n; return n;
}
static int build(int round, int pub, int pl, int raises, int checks, double c0, double c1) {
  int n = nn++, k = 0; nd[n].type = DEC; nd[n].player = pl;
  double me = pl ? c1 : c0, op = pl ? c0 : c1; int facing = op > me, ch;
  if (facing) { ch = fold_node(pl, c0, c1, pub); nd[n].child[k++] = ch; }
  ch = (facing || checks) ? round_end(round, pub, op) : build(round, pub, 1 - pl, raises, 1, c0, c1); nd[n].child[k++] = ch;
  if (raises < 2) { double nc = op + (round ? 4 : 2); ch = build(round, pub, 1 - pl, raises + 1, checks, pl ? c0 : nc, pl ? nc : c1); nd[n].child[k++] = ch; }
  nd[n].nact = k; nd[n].size = nn - n; return n;
}
static void match(const double *g, int k, double *s) {
  double t = 0; for (int a = 0; a < k; a++) t += g[a];
  for (int a = 0; a < k; a++) s[a] = t > 0 ? g[a] / t : 1.0 / k;
}
// one CFR+ walk for player u from node n; values are weighted by the other player's reach
static void walk(Strat reg, Strat avg, int n, const double *r0, const double *r1, int u, double w, double *v) {
  Node *q = &nd[n]; for (int i = 0; i < R; i++) v[i] = 0;
  if (q->type == TERM) {
    for (int i = 0; i < R; i++) for (int j = 0; j < R; j++) { if (u == 0) v[i] += q->U[i][j] * r1[j]; else v[j] -= q->U[i][j] * r0[i]; }
    return;
  }
  double c[R];
  if (q->type == CHANCE) { for (int p = 0; p < R; p++) { walk(reg, avg, q->child[p], r0, r1, u, w, c); for (int i = 0; i < R; i++) v[i] += c[i]; } return; }
  double s[R][3], va[3][R];
  for (int r = 0; r < R; r++) match(reg[n][r], q->nact, s[r]);
  for (int a = 0; a < q->nact; a++) {
    double x[R]; const double *o = q->player ? r1 : r0;
    for (int r = 0; r < R; r++) x[r] = o[r] * s[r][a];
    walk(reg, avg, q->child[a], q->player ? r0 : x, q->player ? x : r1, u, w, c);
    for (int r = 0; r < R; r++) { va[a][r] = c[r]; v[r] += q->player == u ? s[r][a] * c[r] : c[r]; }
  }
  if (q->player == u) for (int r = 0; r < R; r++) for (int a = 0; a < q->nact; a++) {
    double g = reg[n][r][a] + va[a][r] - v[r]; reg[n][r][a] = g > 0 ? g : 0;
    avg[n][r][a] += w * (u ? r1[r] : r0[r]) * s[r][a];
  }
}
static void average(Strat avg, Strat S, int lo, int hi) { for (int n = lo; n < hi; n++) if (nd[n].type == DEC) for (int r = 0; r < R; r++) match(avg[n][r], nd[n].nact, S[n][r]); }
// best reply of player b against strategy S, given the other player's reach at n
static void reply(Strat S, int n, const double *ro, int b, double *v) {
  Node *q = &nd[n]; double c[R]; for (int i = 0; i < R; i++) v[i] = 0;
  if (q->type == TERM) { for (int i = 0; i < R; i++) for (int j = 0; j < R; j++) { if (b == 0) v[i] += q->U[i][j] * ro[j]; else v[j] -= q->U[i][j] * ro[i]; } return; }
  if (q->type == CHANCE) { for (int p = 0; p < R; p++) { reply(S, q->child[p], ro, b, c); for (int i = 0; i < R; i++) v[i] += c[i]; } return; }
  if (q->player == b) { for (int i = 0; i < R; i++) v[i] = -1e9; for (int a = 0; a < q->nact; a++) { reply(S, q->child[a], ro, b, c); for (int i = 0; i < R; i++) if (c[i] > v[i]) v[i] = c[i]; } return; }
  for (int a = 0; a < q->nact; a++) { double x[R]; for (int i = 0; i < R; i++) x[i] = ro[i] * S[n][i][a]; reply(S, q->child[a], x, b, c); for (int i = 0; i < R; i++) v[i] += c[i]; }
}
static double loss(Strat S) { double v[R], t = 0; for (int b = 0; b < 2; b++) { reply(S, 0, ONE, b, v); for (int i = 0; i < R; i++) t += v[i]; } return t / 2; }

static Strat gr, ga;  // scratch for solves
static void clear(int n) { memset(gr[n], 0, nd[n].size * sizeof gr[0]); memset(ga[n], 0, nd[n].size * sizeof ga[0]); }
// simple: trust both reaches
static void solve_simple(int n, const double *r0, const double *r1, int T, Strat out) {
  double v[R]; clear(n);
  for (int t = 1; t <= T; t++) for (int u = 0; u < 2; u++) walk(gr, ga, n, r0, r1, u, t, v);
  average(ga, out, n, n + nd[n].size);
}
// safe (resolving gadget): the opponent may walk away and take what he was already promised
static void solve_safe(int n, int me, const double *mine, const double *promise, int T, Strat out) {
  double v[R], in[R], stay[R] = {0}, leave[R] = {0}; clear(n);
  for (int t = 1; t <= T; t++) for (int u = 0; u < 2; u++) {
    for (int h = 0; h < R; h++) in[h] = stay[h] + leave[h] > 0 ? stay[h] / (stay[h] + leave[h]) : 0.5;
    walk(gr, ga, n, me ? in : mine, me ? mine : in, u, t, v);
    if (u != me) for (int h = 0; h < R; h++) {
      double e = in[h] * v[h] + (1 - in[h]) * promise[h];
      stay[h] = fmax(stay[h] + v[h] - e, 0); leave[h] = fmax(leave[h] + promise[h] - e, 0);
    }
  }
  average(ga, out, n, n + nd[n].size);
}
static void put(Strat to, Strat from, int n) { memcpy(to[n], from[n], sizeof to[0]); }
// the last fold or call: every child ends the hand, so the bot raised and was raised again
static int last_call(int n) { for (int a = 0; a < nd[n].nact; a++) if (nd[nd[n].child[a]].type != TERM) return 0; return 1; }
// before every move. `last` is the plan it has really been following.
static void every(int safe, int n, int me, const double *mine, const double *his, Strat last, int T, Strat final) {
  Node *q = &nd[n]; if (q->type != DEC) return;
  if (q->player == me) {
    double (*plan)[R][3] = calloc(MAXN, sizeof(Strat) / MAXN);
    if (safe) { double promise[R]; reply(last, n, mine, 1 - me, promise); solve_safe(n, me, mine, promise, T, plan); }
    else solve_simple(n, me ? his : mine, me ? mine : his, T, plan);
    put(final, plan, n);
    for (int a = 0; a < q->nact; a++) { double x[R]; for (int h = 0; h < R; h++) x[h] = mine[h] * plan[n][h][a]; every(safe, q->child[a], me, x, his, plan, T, final); }
    free(plan);
  } else for (int a = 0; a < q->nact; a++) {
    double x[R]; for (int h = 0; h < R; h++) x[h] = his[h] * last[n][h][a];
    every(safe, q->child[a], me, mine, x, last, T, final);
  }
}
static int reach_to(Strat S, int n, int to, const double *r0, const double *r1, double *o0, double *o1) {
  if (n == to) { memcpy(o0, r0, sizeof ONE); memcpy(o1, r1, sizeof ONE); return 1; }
  if (to < n || to >= n + nd[n].size || nd[n].type == TERM) return 0;
  for (int a = 0; a < nd[n].nact; a++) {
    double x0[R], x1[R]; memcpy(x0, r0, sizeof x0); memcpy(x1, r1, sizeof x1);
    if (nd[n].type == DEC) for (int r = 0; r < R; r++) { if (nd[n].player == 0) x0[r] *= S[n][r][a]; else x1[r] *= S[n][r][a]; }
    if (reach_to(S, nd[n].child[a], to, x0, x1, o0, o1)) return 1;
  }
  return 0;
}

static const int LEVEL[] = {1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024};
static int sub[256], ns;

static void deal(void) {
  for (int i = 0; i < R; i++) { ONE[i] = 1; for (int j = 0; j < R; j++) for (int p = 0; p < R; p++) {
    int c[R]; for (int q = 0; q < R; q++) c[q] = 2;
    double pr = c[i] / (2.0 * R); c[i]--; pr *= c[j] / (2.0 * R - 1); c[j]--; pr *= (c[p] > 0 ? c[p] : 0) / (2.0 * R - 2);
    P3[i][j][p] = pr; P2[i][j] += pr; } }
}
// tiny random regrets decide the first pass only
static void begin(Strat reg, int seed, int kind) {
  srand48(1000 + seed); if (!seed) return;
  for (int n = 0; n < nn; n++) if (nd[n].type == DEC) {
    double g[3]; if (kind > 1) for (int a = 0; a < 3; a++) g[a] = -log(1 - drand48());
    for (int r = 0; r < R; r++) {
      int pick = kind > 1 ? (int)(drand48() * nd[n].nact) : 0;
      for (int a = 0; a < nd[n].nact; a++) { double e = -log(1 - drand48()); reg[n][r][a] = 1e-9 * (kind == 2 ? g[a] : kind == 3 ? a == pick : e); }
    }
  }
}
int main(int argc, char **argv) {
  if (argc < 5) { fprintf(stderr, "see the top of second_solver.c\n"); return 1; }
  const char *what = argv[1]; int first = atoi(argv[2]), last = atoi(argv[3]), T = atoi(argv[4]);
  int once = !strcmp(what, "once"), moves = !strcmp(what, "moves"), repair = !strcmp(what, "repair"), starts = !strcmp(what, "starts");
  if (once + moves + repair + starts != 1) { fprintf(stderr, "once, moves, repair or starts?\n"); return 1; }
  deal(); build(0, -1, 0, 0, 0, 1, 1);
  for (int n = 0; n < nn; n++) if (nd[n].type == CHANCE) for (int p = 0; p < R; p++) sub[ns++] = nd[n].child[p];
  static Strat reg, avg, B, S, F[3];
  for (int s = first; s <= last; s++) {
    memset(reg, 0, sizeof reg); memset(avg, 0, sizeof avg); begin(reg, s, starts ? T : 1);
    int t = 0; double v[R];
    for (int k = 0; k < 20; k++) {
      int l = LEVEL[k]; if ((repair || moves) && l > 16 && !(moves && l >= 192 && l <= 512)) continue;
      if (moves && l < 3) continue;
      while (t < l) { t++; for (int u = 0; u < 2; u++) walk(reg, avg, 0, ONE, ONE, u, t, v); }
      average(avg, B, 0, nn);
      if (starts) { printf("%d,%d,%.10g\n", s, l, loss(B)); continue; }
      for (int f = 0; f < 3; f++) memcpy(F[f], B, sizeof B);
      for (int g = 0; g < ns; g++) {
        double r0[R], r1[R], promise[R]; int z = sub[g], e = z + nd[z].size; reach_to(B, 0, z, ONE, ONE, r0, r1);
        if (once) { solve_simple(z, r0, r1, T, S); for (int n = z; n < e; n++) put(F[0], S, n); continue; }
        // before every move: the bot plans right before its own decisions, and never while it waits
        for (int me = 0; me < 2; me++) every(0, z, me, me ? r1 : r0, me ? r0 : r1, B, T, F[0]);
        if (moves) for (int me = 0; me < 2; me++) {
          reply(B, z, me ? r1 : r0, 1 - me, promise); solve_safe(z, me, me ? r1 : r0, promise, T, S);
          for (int n = z; n < e; n++) if (nd[n].type == DEC && nd[n].player == me) put(F[1], S, n);
          every(1, z, me, me ? r1 : r0, me ? r0 : r1, B, T, F[2]);
        }
      }
      if (repair) { memcpy(F[1], F[0], sizeof B); memcpy(F[2], F[0], sizeof B);
        for (int g = 0; g < ns; g++) for (int n = sub[g]; n < sub[g] + nd[sub[g]].size; n++) if (nd[n].type == DEC) put(F[last_call(n) ? 1 : 2], B, n); }
      if (once) printf("%d,%d,%.10g,%.10g\n", s, l, loss(B), loss(F[0]));
      else printf("%d,%d,%.10g,%.10g,%.10g,%.10g\n", s, l, loss(B), loss(F[0]), loss(F[1]), loss(F[2]));
      fflush(stdout);
    }
  }
  return 0;
}
