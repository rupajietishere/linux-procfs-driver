#include <linux/init.h>
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Rupajiet");
MODULE_DESCRIPTION("Dynamically loadable kernel module with /proc read support");

static struct proc_dir_entry *custom_proc_node;

static ssize_t rup_read(struct file *file_pointer, char __user *user_space_buffer,
			size_t count, loff_t *offset)
{
	static const char msg[] = "Ack!\n";
	size_t len = sizeof(msg) - 1;

	pr_info("rup_driver: rup_read called (count=%zu, offset=%lld)\n",
		count, *offset);

	return simple_read_from_buffer(user_space_buffer, count, offset,
				       msg, len);
}

static const struct proc_ops driver_proc_ops = {
	.proc_read = rup_read,
};

static int __init rup_module_init(void)
{
	pr_info("rup_module_init: entry\n");

	custom_proc_node = proc_create("rup_driver", 0444, NULL, &driver_proc_ops);
	if (!custom_proc_node) {
		pr_err("rup_module_init: failed to create /proc/rup_driver\n");
		return -ENOMEM;
	}

	pr_info("rup_module_init: exit\n");
	return 0;
}

static void __exit rup_module_exit(void)
{
	pr_info("rup_module_exit: entry\n");
	proc_remove(custom_proc_node);
	pr_info("rup_module_exit: exit\n");
}

module_init(rup_module_init);
module_exit(rup_module_exit);
