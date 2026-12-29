#include "box3d/box3d.h"
#include "box3d/collision.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <stdbool.h>
int main(int c, char **v) {
    FILE *f = fopen(v[1], "r"); char l[400], w[40];
    b3WorldDef wd = b3DefaultWorldDef(); b3WorldId W = b3CreateWorld(&wd);
    b3BodyDef gd = b3DefaultBodyDef(); gd.type = b3_staticBody; gd.position = (b3Vec3){0, -1, 0};
    b3ShapeDef sd = b3DefaultShapeDef();
    b3BoxHull gh = b3MakeBoxHull(20, 1, 20); b3CreateHullShape(b3CreateBody(W, &gd), &sd, &gh.base);
    b3BoxHull bh = b3MakeBoxHull(0.4f, 0.3f, 0.5f);
    const b3HullData *solids[4] = { &bh.base, b3CreateCylinder(1.0f, 0.4f, 0, 12), b3CreateCone(1.0f, 0.5f, 0.2f, 10), b3CreateRock(0.5f) };
    b3BodyId B[1000]; int n = 0, line = 0, i = 0, bad = 0, checked = 0;
    while (fgets(l, sizeof l, f)) {
        line++; float a[8] = {0}; int k = 0; char *p = l; sscanf(l, "%39s", w); p += strlen(w);
        for (char *q = strtok(p, " \n"); q && k < 8; q = strtok(0, " \n")) a[k++] = strtof(q, 0);
        if (!strcmp(w, "body")) { b3BodyDef d = b3DefaultBodyDef(); d.type = b3_dynamicBody; d.position = (b3Vec3){a[0], a[1], a[2]}; d.rotation = (b3Quat){{a[3], a[4], a[5]}, a[6]}; d.isBullet = a[7] != 0; B[n++] = b3CreateBody(W, &d); }
        else if (!strcmp(w, "shape")) { int s = (int)a[0]; b3BodyId b = B[n - 1];
            if (s == 0) { b3Sphere x = {{0, 0, 0}, 0.4f}; b3CreateSphereShape(b, &sd, &x); }
            else if (s == 1) { b3Capsule x = {{0, -0.4f, 0}, {0, 0.4f, 0}, 0.3f}; b3CreateCapsuleShape(b, &sd, &x); }
            else b3CreateHullShape(b, &sd, solids[s - 2]); }
        else if (!strcmp(w, "kill")) { int k = (int)a[0]; b3DestroyBody(B[k]); memmove(B + k, B + k + 1, (n - k - 1) * sizeof *B); n--; }
        else if (!strcmp(w, "join")) i = (int)a[0];
        else if (!strcmp(w, "wheel")) { b3WheelJointDef d = b3DefaultWheelJointDef(); d.base.bodyIdA = B[i - 1]; d.base.bodyIdB = B[i];
            d.base.localFrameA = (b3Transform){{0.5f, 0, 0}, {{a[0], a[1], a[2]}, a[3]}}; d.base.localFrameB = (b3Transform){{-0.5f, 0, 0}, {{0, 0, 0}, 1}};
            d.base.collideConnected = a[4] != 0; d.enableSuspensionSpring = true; d.suspensionHertz = 3; d.suspensionDampingRatio = 0.7f; b3CreateWheelJoint(W, &d); }
        else if (!strcmp(w, "push")) b3Body_ApplyLinearImpulseToCenter(B[(int)a[0]], (b3Vec3){a[1], a[2], a[3]}, true);
        else if (!strcmp(w, "step")) { b3World_Step(W, 1.0f / 60, 4); k = 0; bad = 0; checked = -1; }
        if (!strcmp(w, "at")) { static int j; j = checked < 0 ? 0 : j + 1; checked = 1; b3Vec3 p = b3Body_GetPosition(B[j]);
            if (memcmp(&p, &a[1], 12) && !(isnan(p.x) && isnan(a[1]))) { printf("line %d step %g body %d: C %.9g %.9g %.9g, Fledge %.9g %.9g %.9g\n", line, a[0], j, p.x, p.y, p.z, a[1], a[2], a[3]); return 1; }
            if (isnan(p.x)) { printf("C too: not a number at line %d, step %g\n", line, a[0]); return 0; } }
    }
    printf("equal, %d lines\n", line);
}
