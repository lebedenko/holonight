// SPDX-License-Identifier: GPL-3.0-or-later
#include <fcntl.h>
#include <stdio.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <unistd.h>
int main() {
  mount("devtmpfs", "/dev", "devtmpfs", 0, 0);
  int fd = open("/dev/console", O_RDWR);
  for (int i = 0; i < 3; i++) dup2(fd, i);
  char* mods[] = {"/netfs", "/9pnet", "/9pnet_virtio", "/9p", 0};
  for (int i = 0; mods[i]; i++)
    if (syscall(SYS_finit_module, open(mods[i], O_RDONLY), "", 0)) perror(mods[i]);
  if (mount("usr", "/usr", "9p", MS_RDONLY, "trans=virtio,version=9p2000.L,msize=512000,cache=loose")) perror("mount");
  execl("/bin/bash", "bash", "/boot.sh", NULL);
  perror("bash");
  sleep(100);
}
