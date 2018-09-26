import os
import codecs
import pickle
import itertools
from collections import OrderedDict

import tensorflow as tf
import numpy as np
from model import Model
from dataPro import Dataset, str2input
from dm_utils import StateManager

from utils import get_logger, make_path, clean, create_model, save_model
from utils import print_config, save_config, load_config
from data_utils import load_word2vec, input_from_line


flags = tf.app.flags
flags.DEFINE_boolean("clean",       False,          "clean train folder")
flags.DEFINE_boolean("train",       False,          "Wither train the model")
# configurations for the model
flags.DEFINE_integer("char_dim",    100,            "Embedding size for characters")
flags.DEFINE_integer("lstm_dim",    50,             "Num of hidden units in LSTM")
flags.DEFINE_integer("seq_len",     10,             "the length of sentence")

# configurations for training
flags.DEFINE_float("clip",          1,              "Gradient clip")
flags.DEFINE_float("dropout",       0,            "Dropout rate")
flags.DEFINE_integer("batch_size",  10,             "batch size")
flags.DEFINE_float("lr",            0.001,          "Initial learning rate")
flags.DEFINE_float("margin",        0.1,            "Margin value for loss")
flags.DEFINE_float("sim_thr",       0.8,            "Similarity value")
flags.DEFINE_string("optimizer",    "adam",         "Optimizer for training")
flags.DEFINE_boolean("pre_emb",     True,           "Wither use pre-trained embedding")

flags.DEFINE_integer("max_epoch",   100,            "maximum training epochs")
flags.DEFINE_integer("steps_check", 100,            "steps per checkpoint")

flags.DEFINE_string("ckpt_path",    "ckpt",         "Path to save model")
flags.DEFINE_string("summary_path", "tfboard_log",  "Path to store summaries")
flags.DEFINE_string("log_path",     "log",          "File for log")
flags.DEFINE_string("result_path",  "result",       "Path for results")

flags.DEFINE_string("log_file",     "train.log",    "File for log")
flags.DEFINE_string("map_file",     "maps.pkl",     "file for maps")
flags.DEFINE_string("config_file",  "config_file",  "File for config")
flags.DEFINE_string("emb_file",     "wiki_100.utf8", "Path for pre_trained embedding")


FLAGS = tf.app.flags.FLAGS
assert FLAGS.clip < 5.1, "gradient clip should't be too much"
assert 0 <= FLAGS.dropout < 1, "dropout rate between 0 and 1"
assert FLAGS.lr > 0, "learning rate must larger than zero"
assert FLAGS.optimizer in ["adam", "sgd", "adagrad"]

# limit use GPU index
os.environ['CUDA_VISIBLE_DEVICES'] = '3' # '0,1' 使用 GPU 0，1
# set log level
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# limit GPU memory
tf_config = tf.ConfigProto()
tf_config.gpu_options.allow_growth = True

# tf_config.gpu_options.per_process_gpu_memory_fraction = 0.4  #占用40%显存


# config for the model
def config_model(char_to_id):
    config = OrderedDict()
    config["num_chars"] = len(char_to_id)
    config["char_dim"] = FLAGS.char_dim
    config["lstm_dim"] = FLAGS.lstm_dim
    config["batch_size"] = int(FLAGS.batch_size)

    config["emb_file"] = FLAGS.emb_file
    config["clip"] = FLAGS.clip
    config["dropout_keep"] = 1.0 - FLAGS.dropout
    config["optimizer"] = FLAGS.optimizer
    config["lr"] = FLAGS.lr
    config["pre_emb"] = FLAGS.pre_emb

    config["seq_len"] = FLAGS.seq_len
    config["margin"] = FLAGS.margin
    config["sim_thr"] = FLAGS.sim_thr

    config["summary_path"] = FLAGS.summary_path

    return config


def evaluate(sess, model, name, dataset, logger):

    # precision rate = TP / (TP + FP)
    # recall rate = TP / (TP + FN)
    # accuracy = (TP + TN) / (TP + FP + TN + FN)
    # F1-score = 2 * precision rate * recall rate / (precision rate + recall rate)

    batch_size = 1000
    # data_num = dataset.dev_num if name=='dev' else dataset.test_num
    # nb_func = dataset.next_dev_batch if name=='dev' else dataset.next_test_batch
    class_num = dataset.class_num
    nb_func = dataset.next_dev_batch
    preds = []
    for _ in range(10 * class_num):
        batch = nb_func(batch_size)
        sim_value, pred = model.run_step(sess, name, batch)
        preds.append(pred)

    acc_num = len([1 for pi in preds if pi==0])
    acc = acc_num/len(preds)

    logger.info(f"\t{name:<5}  num: {acc_num:4}/{len(preds):4}, {name:<5} acc: {acc:<.3f} ")

    if name == "dev":
        best_dev_acc = model.best_dev_acc.eval()
        if acc > best_dev_acc:
            tf.assign(model.best_dev_acc, acc).eval()
        return acc > best_dev_acc, acc
    elif name == "test":
        best_test_acc = model.best_test_acc.eval()
        if acc > best_test_acc:
            tf.assign(model.best_test_acc, acc).eval()
        return acc > best_test_acc, acc


def train():
    # load data sets
    dataset = Dataset("./data/intentions.csv", FLAGS.seq_len)
    char_to_id, id_to_char = dataset.char_to_id, dataset.id_to_char

    with open(FLAGS.map_file, "wb") as f:
        pickle.dump([char_to_id, id_to_char], f)

    # make path for store log and model if not exist
    make_path(FLAGS)
    config = config_model(char_to_id)
    save_config(config, FLAGS.config_file)

    log_path = os.path.join(FLAGS.log_path, FLAGS.log_file)
    logger = get_logger(log_path)
    print_config(config, logger)

    with tf.Session(config=tf_config) as sess:

        model = create_model(sess, Model, FLAGS.ckpt_path, load_word2vec, config, id_to_char, logger)
        logger.info("Start training")
        losses = []
        acces = []
        for _ in range(8000):
            batch = dataset.next_batch(config['batch_size'])
            step, loss, acc, summary_op = model.run_step(sess, 'train', batch)
            model.writer.add_summary(summary_op, step)
            losses.append(loss)
            acces.append(acc)
            if step % FLAGS.steps_check == 0:
                logger.info(f'Step {step:5}：')
                logger.info(f'\ttrain loss: {np.mean(losses):>9.6f}, train acc:{np.mean(acces):>6.3f}')
                losses = []
                acces = []

                # best, acc = evaluate(sess, model, "dev", dataset, logger)
                # if best:
                #     ckpt_fn = os.path.join(FLAGS.ckpt_path, "model_{:.3f}_{}_.ckpt".format(acc, step))
                #     save_model(sess, model, ckpt_fn, logger)
                    # evaluate(sess, model, "test", dataset, logger)

def text_preprocess(tag_dic, tag2char, line):

    def _del_start(text, tag):
        if text == '':
            return text

        end_idx = 10 if len(text)>10 else len(text)
        for i in range(end_idx, 0, -1):
            if text[:i] in tag_dic[tag]:
                return _del_start(text[i:], tag)
        return text

        # for i, char_ in enumerate(text):
        #     if char_ not in tag_dic[tag] and char_ != ' ':
        #         text = text[i:]
        #         return text
        # return ''
    def _del_end(text, tag):
        if text == '':
            return text

        start_idx = 10 if len(text)>10 else len(text)

        for i in range(start_idx, 0, -1):
            if text[-i:] in tag_dic[tag]:
                return _del_end(text[:-i], tag)
        return text
        # for i, char_ in enumerate(text[::-1]):
        #     if char_ not in tag_dic[tag] and char_ != ' ':
        #         return text if i==0 else text[:-i]
        # return ''
    def _change_start(text, tag):
        for i, char_ in enumerate(text):
            if char_ not in tag_dic[tag] and char_ != ' ':
                text = tag2char[tag] + text[i:]
                return text
        return tag2char[tag]
    def _change_end(text, tag):
        if text == '':
            return text

        start_idx = 10 if len(text)>10 else len(text)

        for i in range(start_idx, 0, -1):
            if text[-i:] in tag_dic[tag]:
                return text[:-i]+tag2char[tag]
        return text

    def _change_all(text, tag):
        for word in tag_dic[tag]:
            if word in text:
                while (word in text):
                    start_idx = line.find(word)
                    end_idx = start_idx+len(word)
                    text = text[:start_idx] + tag2char[tag] + text[end_idx:]
        return text

    line = line.strip()
    line = line.replace(' ', '')
    if _del_start(line, 't_语气词') == '':
        return line, True

    # 去除首尾语气词
    line = _del_start(line, 't_语气词')
    line = _del_end(line, 't_语气词')

    # 替换疑问词
    # line = _change_end(line, 't_疑问词')

    # 直接匹配：还款、关系词、今天、明天、具体时间、最近时间、数字
    line = _change_all(line, 't_还款')
    # line = _change_all(line, 't_关系')
    line = _change_all(line, 't_时间_明天')
    line = _change_all(line, 't_时间_最近')
    line = _change_all(line, 't_时间_具体')
    line = _change_all(line, 't_时间_今天')
    line = _change_all(line, 't_日期')
    line = _change_all(line, 't_数字')

    return line, False


def evaluate_line():
    config = load_config(FLAGS.config_file)
    logger = get_logger(FLAGS.log_file)

    dataset = Dataset("./data/intentions.csv", config['seq_len'])
    char_to_id, id_to_char = dataset.char_to_id, dataset.id_to_char
    qChar = dataset.sentences_char
    qInput = dataset.sentences_list_input
    s2l = dataset.sentences2label

    # with open(FLAGS.map_file, "rb") as f:
    #     char_to_id, id_to_char = pickle.load(f)

    tag_dic = {}
    current_tag = None
    word_list = []
    for line in open('./data/tags.txt'):
        data = line.strip()
        if len(data) == 0:
            continue
        if data[:2] == 't_':
            if current_tag is not None:
                tag_dic[current_tag] = sorted(set(word_list), key=lambda x:len(x), reverse=True)
            current_tag = data[:-1]
            word_list = []
        else:
            word_list.append(data)

    tag2char = {}
    for line in open('./data/tag2char.txt'):
        tag, char = line.strip().split(':')
        tag2char[tag] = char

    state_manager = StateManager('./data/intention_action.csv',
                                './data/states.csv',
                                './data/state_transitional.csv',
                                '(- - - 0)')

    with tf.Session(config=tf_config) as sess:
        model = create_model(sess, Model, FLAGS.ckpt_path, load_word2vec, config, id_to_char, logger)
        while True:
            print('当前状态：{}. 坐席: {}'.format(state_manager.current_state, state_manager.getAnswer()))
            line = input("{:19}用户: ".format(''))

            if line=='init':
                state_manager.current_state = state_manager.initState
                print('\n\n\n')
            elif line =='quit':
                break
            else:

                line, is_yuqici = text_preprocess(tag_dic, tag2char, line)

                print(line)

                if is_yuqici:
                    print(1.0,'p_语气词', '\n')
                    state_manager.transState('p_语气词')
                else:
                    batch = [
                        [str2input(line, char_to_id, dataset.seq_len) for i in range(len(qInput))],
                        qInput]

                    max_value, pred = model.run_step(sess, 'test', batch)

                    print(max_value,qChar[pred],s2l[qChar[pred]], '\n')

                    state_manager.transState(s2l[qChar[pred]])



def evaluate_line_classify():
    config = load_config(FLAGS.config_file)
    logger = get_logger(FLAGS.log_file)

    dataset = Dataset("./data/intentions.csv", config['seq_len'])
    char_to_id, id_to_char = dataset.char_to_id, dataset.id_to_char
    qChar = dataset.sentences_char
    qInput = dataset.sentences_list_input
    s2l = dataset.sentences2label

    # with open(FLAGS.map_file, "rb") as f:
    #     char_to_id, id_to_char = pickle.load(f)

    tag_dic = {}
    current_tag = None
    word_list = []
    for line in open('./data/tags.txt'):
        data = line.strip()
        if len(data) == 0:
            continue
        if data[:2] == 't_':
            if current_tag is not None:
                tag_dic[current_tag] = sorted(set(word_list), key=lambda x:len(x), reverse=True)
            current_tag = data[:-1]
            word_list = []
        else:
            word_list.append(data)

    tag2char = {}
    for line in open('./data/tag2char.txt'):
        tag, char = line.strip().split(':')
        tag2char[tag] = char

    state_manager = StateManager('./data/intention_action.csv',
                                './data/states.csv',
                                './data/state_transitional.csv',
                                '(- - - 0)')

    with tf.Session(config=tf_config) as sess:
        model = create_model(sess, Model, FLAGS.ckpt_path, load_word2vec, config, id_to_char, logger)
        while True:
            #print('当前状态：{}. 坐席: {}'.format(state_manager.current_state, state_manager.getAnswer()))
            line = input("{:19}用户: ".format(''))

            if line=='init':
                state_manager.current_state = state_manager.initState
                print('\n\n\n')
            elif line =='quit':
                break
            else:

                line, is_yuqici = text_preprocess(tag_dic, tag2char, line)

                print(line)

                if is_yuqici:
                    print(1.0,'p_语气词', '\n')
                    state_manager.transState('p_语气词')
                else:
                    batch = [
                        [str2input(line, char_to_id, dataset.seq_len) for i in range(len(qInput))],
                        qInput]

                    max_value, pred = model.run_step(sess, 'test', batch)

                    print(max_value,qChar[pred],s2l[qChar[pred]], '\n')

                    #state_manager.transState(s2l[qChar[pred]])


def main(_):

    if FLAGS.train:
        if FLAGS.clean:
            clean(FLAGS)
        train()
    else:
        evaluate_line_classify()


if __name__ == "__main__":
    tf.app.run(main)



