import aiotieba
import asyncio
import time
import pandas
import jieba
from wordcloud import WordCloud
from aiotieba.enums import ThreadSortType
from aiotieba.api.get_threads import Thread
from aiotieba.api.get_posts import Post
import stopwordsiso as stopwords
import random
async def get_posts(tid: int, pn: int):
    await asyncio.sleep(random.uniform(0.1,0.3))
    async with aiotieba.Client() as client:
        res = await client.get_posts(tid, pn)
        return res
async def get_comments(tid: int, pid: int, pn: int):
    await asyncio.sleep(random.uniform(0.1,0.3))
    async with aiotieba.Client() as client:
        res = await client.get_comments(tid, pid, pn)
        return res
async def get_threads(fid: str, rn: int, pn: int):
    async with aiotieba.Client() as client:
        res = await client.get_threads(fid, pn=pn, rn=rn, sort=ThreadSortType.CREATE)
        return res

#content = ""
content = []
info = {'title':[], 'name':[], 'view_num':[], 'reply_num':[], 'agree':[], 'create_time':[], 'url':[]}
authors = {'name':[], 't_num':[], 'r_num':[], 'view_num':[], 'reply_num':[], 'agree_num':[]}
index = {}
commentsinf = {'text':[], 'name':[], 'url':[], 'floor':[], 'agree':[], 'disagree':[], 'create_time':[]}
async def fetch_page(page_num, info_lock, authors_lock, commentsinf_lock, content_lock):
    global content
    global info
    global authors
    global index
    global commentsinf
    tnum = 1
    res = await get_threads("", 100, page_num)
    for thread in res:
        pnum = 1
        if thread.create_time > 1751299200 and thread.create_time < 1753977600:
            print('第',tnum,'个帖子:', time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(thread.create_time)))
            tnum+=1
            async with authors_lock:
                if(thread.user.nick_name_new not in index):
                    index[thread.user.nick_name_new] = len(authors['name'])
                    authors['name'].append(thread.user.nick_name_new)
                    authors['t_num'].append(1)
                    authors['r_num'].append(0)
                    authors['view_num'].append(thread.view_num)
                    authors['reply_num'].append(thread.reply_num)
                    authors['agree_num'].append(thread.agree)
                else:
                    j = index[thread.user.nick_name_new]
                    authors['t_num'][j] += 1
                    authors['view_num'][j] += thread.view_num
                    authors['reply_num'][j] += thread.reply_num
                    authors['agree_num'][j] += thread.agree
            async with info_lock:
                info['title'].append(thread.title)
                info['name'].append(thread.user.nick_name_new)
                info['view_num'].append(thread.view_num)
                info['reply_num'].append(thread.reply_num)
                info['agree'].append(thread.agree)
                info['create_time'].append(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(thread.create_time)))
                info['url'].append('https://tieba.baidu.com/p/' + str(thread.tid))
            async with content_lock:
                #content += thread.text + '。'
                content += jieba.lcut(thread.text)
            p_pn = 1
            post_has_more = True
            while post_has_more:
                posts = await get_posts(thread.tid, p_pn)
                if posts.has_more:
                    p_pn += 1
                post_has_more = posts.has_more
                for post in posts.objs:
                    if post.floor != 1:
                        print('第', pnum, '个评论')
                        pnum += 1
                        cnum = 1
                        async with authors_lock:
                            if(post.user.nick_name_new not in index):
                                index[post.user.nick_name_new] = len(authors['name'])
                                authors['name'].append(post.user.nick_name_new)
                                authors['t_num'].append(0)
                                authors['r_num'].append(1)
                                authors['view_num'].append(0)
                                authors['reply_num'].append(0)
                                authors['agree_num'].append(0)
                            else:
                                j = index[post.user.nick_name_new]
                                authors['r_num'][j] += 1
                        async with commentsinf_lock:
                            commentsinf['text'].append(post.text)
                            commentsinf['url'].append('https://tieba.baidu.com/p/' + str(post.tid))
                            commentsinf['name'].append(post.user.nick_name_new)
                            commentsinf['floor'].append(post.floor)
                            commentsinf['agree'].append(post.agree)
                            commentsinf['disagree'].append(post.disagree)
                            commentsinf['create_time'].append(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(post.create_time)))
                        async with content_lock:
                            #content += post.text + '。'
                            content += jieba.lcut(post.text)
                        c_pn = 1
                        comment_has_more = True
                        while comment_has_more:
                            comments = await get_comments(thread.tid, post.pid, c_pn)
                            if comments.has_more:
                                c_pn += 1
                            comment_has_more = comments.has_more
                            for comment in comments.objs:
                                print('第', cnum, '个楼中楼')
                                cnum += 1
                                async with commentsinf_lock:
                                    commentsinf['text'].append(comment.text)
                                    commentsinf['url'].append('https://tieba.baidu.com/p/' + str(comment.tid))
                                    commentsinf['name'].append(comment.user.nick_name_new)
                                    commentsinf['floor'].append(comment.floor)
                                    commentsinf['agree'].append(comment.agree)
                                    commentsinf['disagree'].append(comment.disagree)
                                    commentsinf['create_time'].append(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(comment.create_time)))
                                async with authors_lock:
                                    if(comment.user.nick_name_new not in index):
                                        index[comment.user.nick_name_new] = len(authors['name'])
                                        authors['name'].append(comment.user.nick_name_new)
                                        authors['t_num'].append(0)
                                        authors['r_num'].append(1)
                                        authors['view_num'].append(0)
                                        authors['reply_num'].append(0)
                                        authors['agree_num'].append(0)
                                    else:
                                        j = index[comment.user.nick_name_new]
                                        authors['r_num'][j] += 1
                                async with content_lock:
                                    #content += comment.text + '。'
                                    content += jieba.lcut(comment.text)

async def fetch_all_pages(total_pages):
    info_lock = asyncio.Lock()
    authors_lock = asyncio.Lock()
    commentsinf_lock = asyncio.Lock()
    content_lock = asyncio.Lock()
    tasks = [fetch_page(page_num, info_lock, authors_lock, commentsinf_lock, content_lock) for page_num in range(1, total_pages + 1)]
    batch_size = 5
    for i in range(0, len(tasks), batch_size):
        await asyncio.gather(*tasks[i:i + batch_size])
    # await asyncio.gather(*tasks)

if __name__ == "__main__":
    total_pages = 65
    asyncio.run(fetch_all_pages(total_pages))
    info_df = pandas.DataFrame(info)
    authors_df = pandas.DataFrame(authors)
    comments_df = pandas.DataFrame(commentsinf)

    chinese_stop_words = stopwords.stopwords("zh")
    #words = jieba.lcut(content)
    #newwords = [word for word in words if word not in chinese_stop_words]
    newwords = [word for word in content if word not in chinese_stop_words]
    f = pandas.DataFrame(pandas.value_counts(newwords))
    f.to_excel('./2025/7月词云.xlsx')

    stopwords_sp = ["的","是","了", "我", "你", "在", "就", "有", "啊", "和", "也", "吗", "都", "吧", "她", "这", "说", "看", "不", "就是", "不是", "这个", "好", "什么", "没有", "没", "想", "感觉", "知道", "已经", "真的", "自己", "被", "把", "人", "能", "怎么", "还是", "还"]
    newwords_sp = [word for word in newwords if word not in stopwords_sp]

    newcontent = " ".join(newwords_sp)
    wordcloud = WordCloud(font_path='simkai.ttf', width=2000, height=1400, background_color='white', max_words=300).generate(newcontent)
    wordcloud.to_file('./2025/7月词云.png')
    with pandas.ExcelWriter('./2025/7月统计' + '.xlsx') as writer:
        info_df.to_excel(writer, sheet_name='Sheet1')
        authors_df.to_excel(writer, sheet_name='Sheet2')

        comments_df.to_excel(writer, sheet_name='Sheet3')
