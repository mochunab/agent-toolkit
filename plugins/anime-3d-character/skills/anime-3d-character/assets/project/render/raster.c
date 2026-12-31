/* Depth-buffer rasteriser for studio.py. Vertices are already in pixels; w is the perspective divisor. */
#include <math.h>
#include <pthread.h>
typedef struct { const float *p; const int *f; const unsigned char *cull; int nt, W, H, y0, y1; float *Z, *B; int *T; } Job;
static void *band(void *a) {
    Job *j = a; int W = j->W;
    for (int t = 0; t < j->nt; t++) {
        const float *A = j->p + 4 * j->f[3 * t], *B = j->p + 4 * j->f[3 * t + 1], *C = j->p + 4 * j->f[3 * t + 2];
        float D = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1]);
        if (fabsf(D) < 1e-9f || (j->cull[t] && D > 0)) continue;
        int xa = (int)floorf(fminf(A[0], fminf(B[0], C[0]))), xb = (int)ceilf(fmaxf(A[0], fmaxf(B[0], C[0])));
        int ya = (int)floorf(fminf(A[1], fminf(B[1], C[1]))), yb = (int)ceilf(fmaxf(A[1], fmaxf(B[1], C[1])));
        if (xa < 0) xa = 0; if (xb > W - 1) xb = W - 1; if (ya < j->y0) ya = j->y0; if (yb > j->y1 - 1) yb = j->y1 - 1;
        for (int y = ya; y <= yb; y++) for (int x = xa; x <= xb; x++) {
            float gx = x + .5f - A[0], gy = y + .5f - A[1];
            float u = (gx * (C[1] - A[1]) - (C[0] - A[0]) * gy) / D, v = ((B[0] - A[0]) * gy - gx * (B[1] - A[1])) / D;
            if (u < -1e-5f || v < -1e-5f || u + v > 1.00001f) continue;
            float a0 = (1 - u - v) / A[3], b0 = u / B[3], c0 = v / C[3], s = a0 + b0 + c0; b0 /= s; c0 /= s;
            float z = A[2] * (1 - b0 - c0) + B[2] * b0 + C[2] * c0; int k = y * W + x;
            if (z > j->Z[k]) { j->Z[k] = z; j->T[k] = t; j->B[2 * k] = b0; j->B[2 * k + 1] = c0; }
        }
    }
    return 0;
}
void raster(const float *p, const int *f, const unsigned char *cull, int nt, int W, int H, float *Z, int *T, float *B, int threads) {
    pthread_t th[16]; Job jb[16]; if (threads > 16) threads = 16;
    for (int i = 0; i < threads; i++) { jb[i] = (Job){p, f, cull, nt, W, H, H * i / threads, H * (i + 1) / threads, Z, B, T}; pthread_create(th + i, 0, band, jb + i); }
    for (int i = 0; i < threads; i++) pthread_join(th[i], 0);
}
