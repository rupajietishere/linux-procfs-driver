#include <linux/init.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Rupajiet");
MODULE_DESCRIPTION("Dynamically loadable kernel module with /proc read and write support");

#define BUF_SIZE 256

static struct proc_dir_entry *custom_proc_node;
static char kernel_buffer[BUF_SIZE] = "Ack!\n";
static size_t kernel_buffer_len = 5;
static DEFINE_MUTEX(rup_lock);

static ssize_t rup_read(struct file *file_pointer, char __user *user_space_buffer,
			size_t count, loff_t *offset)
{
	ssize_t ret;

	pr_info("rup_driver: rup_read called (count=%zu, offset=%lld)\n",
		count, *offset);

	if (mutex_lock_interruptible(&rup_lock))
		return -ERESTARTSYS;

	ret = simple_read_from_buffer(user_space_buffer, count, offset,
				      kernel_buffer, kernel_buffer_len);

	mutex_unlock(&rup_lock);
	return ret;
}

static ssize_t rup_write(struct file *file_pointer,
			 const char __user *user_space_buffer,
			 size_t count, loff_t *offset)
{
	ssize_t ret;

	pr_info("rup_driver: rup_write called (count=%zu, offset=%lld)\n",
		count, *offset);

	if (count >= BUF_SIZE)
		return -EINVAL;

	if (mutex_lock_interruptible(&rup_lock))
		return -ERESTARTSYS;

	memset(kernel_buffer, 0, BUF_SIZE);
	ret = simple_write_to_buffer(kernel_buffer, BUF_SIZE - 1, offset,
				     user_space_buffer, count);
	if (ret < 0) {
		mutex_unlock(&rup_lock);
		return ret;
	}

	kernel_buffer_len = ret;
	mutex_unlock(&rup_lock);

	pr_info("rup_driver: stored %zu bytes in kernel_buffer\n",
		kernel_buffer_len);
	return ret;
}

static const struct proc_ops driver_proc_ops = {
	.proc_read = rup_read,
	.proc_write = rup_write,
};

static int __init rup_module_init(void)
{
	pr_info("rup_module_init: entry\n");

	custom_proc_node = proc_create("rup_driver", 0666, NULL, &driver_proc_ops);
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
