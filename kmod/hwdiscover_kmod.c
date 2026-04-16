// SPDX-License-Identifier: GPL-2.0
#include <linux/init.h>
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/smp.h>
#include <linux/utsname.h>

#define HWDISCOVER_PROC_NAME "hwdiscover"

static struct proc_dir_entry *hwdiscover_entry;

static int hwdiscover_show(struct seq_file *m, void *v)
{
	seq_printf(m, "name: hwdiscover_kmod\n");
	seq_printf(m, "kernel_release: %s\n", init_uts_ns.name.release);
	seq_printf(m, "possible_cpus: %u\n", num_possible_cpus());
	seq_printf(m, "online_cpus: %u\n", num_online_cpus());
	return 0;
}

static int hwdiscover_open(struct inode *inode, struct file *file)
{
	return single_open(file, hwdiscover_show, NULL);
}

static const struct proc_ops hwdiscover_proc_ops = {
	.proc_open = hwdiscover_open,
	.proc_read = seq_read,
	.proc_lseek = seq_lseek,
	.proc_release = single_release,
};

static int __init hwdiscover_init(void)
{
	hwdiscover_entry = proc_create(HWDISCOVER_PROC_NAME, 0444, NULL, &hwdiscover_proc_ops);
	if (!hwdiscover_entry)
		return -ENOMEM;

	pr_info("hwdiscover_kmod loaded\n");
	return 0;
}

static void __exit hwdiscover_exit(void)
{
	if (hwdiscover_entry)
		proc_remove(hwdiscover_entry);

	pr_info("hwdiscover_kmod unloaded\n");
}

module_init(hwdiscover_init);
module_exit(hwdiscover_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("GitHub Copilot");
MODULE_DESCRIPTION("Minimal kernel-side anchor for hardware discovery integration");
